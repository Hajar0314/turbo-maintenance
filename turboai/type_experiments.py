"""Nested, engine-grouped experiments for the HPT / HPT+LPT classifier."""
import argparse
import json
import shutil
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from turboai import config
from turboai.features import add_condition_residuals, add_relative, add_temporal_trends

try:
    from lightgbm import LGBMClassifier
except ImportError:
    LGBMClassifier = None

SEED = 0
N_OUTER_SPLITS = 4
N_INNER_SPLITS = 3
REFERENCE_FLIGHTS = 10
TREND_WINDOW = 5


def _type_designs(dev: pd.DataFrame) -> dict[str, tuple[pd.DataFrame, list[str], dict]]:
    metadata = {"split", "dataset", "role", "unit", "cycle", "Fc", "hs", "hs_variable", "rul", "n_samples",
                "is_degraded", "mode"}
    all_features = [c for c in dev if c not in metadata and pd.api.types.is_numeric_dtype(dev[c])]
    sensors = [c for c in all_features if c.rsplit("_", 1)[0] not in config.CONDITION_VARS]
    condition_means = [f"{name}_mean" for name in config.CONDITION_VARS]

    designs = {
        "brut_sans_conditions": (dev, sensors, {}),
        "brut_avec_conditions": (dev, all_features, {"keep_conditions": True}),
        "relatif10_sans_conditions": (add_relative(dev, sensors, REFERENCE_FLIGHTS), sensors,
                                      {"relative": REFERENCE_FLIGHTS}),
        "relatif10_avec_conditions": (add_relative(dev, all_features, REFERENCE_FLIGHTS), all_features,
                                      {"relative": REFERENCE_FLIGHTS, "keep_conditions": True}),
    }

    relative = add_relative(dev, sensors, REFERENCE_FLIGHTS)
    trended = add_temporal_trends(relative, sensors, TREND_WINDOW)
    designs["relatif10_tendances5"] = (
        trended, sensors + [f"trend_{name}" for name in sensors],
        {"relative": REFERENCE_FLIGHTS, "temporal_trend": TREND_WINDOW},
    )

    residuals = add_condition_residuals(dev, sensors, condition_means, REFERENCE_FLIGHTS)
    residuals = add_relative(residuals, sensors, REFERENCE_FLIGHTS)
    designs["residus_conditions10"] = (
        residuals, sensors,
        {"relative": REFERENCE_FLIGHTS, "condition_residuals": True},
    )
    return designs


def _search_space(name: str):
    if name == "logreg":
        return (make_pipeline(StandardScaler(), LogisticRegression(
            max_iter=5000, class_weight="balanced", random_state=SEED)),
            {"logisticregression__C": [0.01, 0.1, 1.0, 10.0]})
    if name == "svm":
        return (make_pipeline(StandardScaler(), SVC(class_weight="balanced", random_state=SEED)),
                {"svc__kernel": ["linear", "rbf"], "svc__C": [0.1, 1.0, 10.0]})
    if name == "rf":
        return (RandomForestClassifier(n_estimators=150, class_weight="balanced", n_jobs=-1,
                                       random_state=SEED),
                {"max_features": ["sqrt"], "min_samples_leaf": [1, 3], "max_depth": [None, 12]})
    if name == "lgbm" and LGBMClassifier is not None:
        return (LGBMClassifier(class_weight="balanced", random_state=SEED, n_jobs=-1, verbose=-1),
                {"n_estimators": [100, 200], "learning_rate": [0.05], "num_leaves": [7, 15]})
    raise ValueError(f"Modèle inconnu ou indisponible : {name}")


def _score(y_true, pred) -> dict:
    return {"f1_macro": float(f1_score(y_true, pred, average="macro", zero_division=0)),
            "balanced_accuracy": float(balanced_accuracy_score(y_true, pred))}


def _assert_reference_is_healthy(dev: pd.DataFrame) -> None:
    first = dev.sort_values(["unit", "cycle"]).groupby("unit").head(REFERENCE_FLIGHTS)
    if first.groupby("unit").size().ne(REFERENCE_FLIGHTS).any():
        raise ValueError(f"Chaque moteur de développement doit avoir {REFERENCE_FLIGHTS} vols de référence.")
    if first["is_degraded"].any():
        raise ValueError(f"Les {REFERENCE_FLIGHTS} premiers vols de chaque moteur doivent être sains.")


def train_primary_model(flights: pd.DataFrame, scores: pd.DataFrame,
                        models_dir: Path = config.MODELS_DIR) -> bool:
    """Retune the existing relative-sensor logistic model if engine-CV beats the constant baseline."""
    dev_mask, _ = config.split_roles(flights)
    dev = flights.loc[dev_mask].copy()
    _assert_reference_is_healthy(dev)
    baseline = scores.loc[scores["model"].eq("baseline")].iloc[0]
    primary = scores.loc[(scores["variant"] == "relatif10_sans_conditions") & (scores["model"] == "logreg")]
    best = primary.iloc[0]
    if best.f1_macro <= baseline.f1_macro or best.balanced_accuracy <= baseline.balanced_accuracy:
        print("La stratégie primaire ne dépasse pas les deux métriques de la baseline : modèle type.joblib inchangé.")
        return False

    degraded = dev[dev["is_degraded"].eq(1)].sort_values(["unit", "cycle"])
    groups, y = degraded["unit"].to_numpy(), degraded["mode"].to_numpy()
    frame, features, options = _type_designs(dev)["relatif10_sans_conditions"]
    search = _fit_tuned(best.model, frame.loc[degraded.index, features].astype(float),
                        y, groups, N_OUTER_SPLITS)
    bundle = {
        "model": search.best_estimator_,
        "features": features,
        "source_features": features,
        "sensor_features": features,
        "threshold": None,
        "name": best.model,
        "task": "type",
        "relative": options["relative"],
        "type_transform": "relative",
        "temporal_trend": 0,
        "condition_residuals": False,
        "type_keep_conditions": False,
        "sklearn": sklearn.__version__,
        "cv_f1_macro": float(best.f1_macro),
        "cv_balanced_accuracy": float(best.balanced_accuracy),
        "cv_protocol": "nested GroupKFold par moteur (4 plis externes, 3 internes)",
        "best_params": search.best_params_,
        "full_dev_inner_f1_macro": float(search.best_score_),
    }
    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    active_model, legacy_model = models_dir / "type.joblib", models_dir / "type_legacy.joblib"
    if active_model.exists() and not legacy_model.exists():
        shutil.copy2(active_model, legacy_model)
    joblib.dump(bundle, active_model)
    print(f"Modèle sauvegardé : {active_model} (relatif10_sans_conditions/{best.model}; "
          f"F1 macro={best.f1_macro:.3f}, balanced accuracy={best.balanced_accuracy:.3f}, "
          f"hyperparamètres={search.best_params_}).")
    return True


def _fit_tuned(name: str, x, y, groups, n_splits: int) -> GridSearchCV:
    estimator, params = _search_space(name)
    search = GridSearchCV(estimator, params, scoring="f1_macro", cv=GroupKFold(n_splits=n_splits),
                          n_jobs=1, refit=True, error_score="raise")
    search.fit(x, y, groups=groups)
    return search


def run_experiments(flights: pd.DataFrame, models_dir: Path = config.MODELS_DIR) -> pd.DataFrame:
    """Run nested GroupKFold using development engines only; save a candidate only if it beats both baselines."""
    dev_mask, _ = config.split_roles(flights)
    dev = flights.loc[dev_mask].copy()
    _assert_reference_is_healthy(dev)
    degraded = dev[dev["is_degraded"].eq(1)].sort_values(["unit", "cycle"]).copy()
    y = degraded["mode"].to_numpy()
    groups = degraded["unit"].to_numpy()
    engines = np.unique(groups)
    if len(engines) < N_OUTER_SPLITS + N_INNER_SPLITS:
        raise ValueError("Trop peu de moteurs de développement pour les validations imbriquées.")

    outer = GroupKFold(n_splits=N_OUTER_SPLITS)
    outer_splits = list(outer.split(np.zeros(len(y)), y, groups))
    for train_idx, valid_idx in outer_splits:
        if set(groups[train_idx]) & set(groups[valid_idx]):
            raise AssertionError("Fuite de moteurs entre apprentissage et validation externe.")
        if set(y[train_idx]) != set(np.unique(y)) or set(y[valid_idx]) != set(np.unique(y)):
            raise ValueError("Chaque pli externe doit contenir les deux types de panne.")

    baseline_pred = np.full(len(y), "HPT+LPT", dtype=object)
    rows = [{"variant": "baseline_HPT+LPT", "model": "baseline", **_score(y, baseline_pred),
             "outer_params": ""}]
    predictions = pd.DataFrame({"unit": groups, "cycle": degraded["cycle"].to_numpy(),
                                "y_true": y, "baseline_HPT+LPT": baseline_pred})
    fold_candidates = [[] for _ in outer_splits]
    if LGBMClassifier is None:
        model_names = ["logreg", "svm", "rf"]
    else:
        model_names = ["logreg", "svm", "rf", "lgbm"]

    designs = _type_designs(dev)
    for variant, (frame, features, _options) in designs.items():
        x = frame.loc[degraded.index, features].astype(float)
        for name in model_names:
            print(f"Validation imbriquée : {variant} / {name}", flush=True)
            oof = np.empty(len(y), dtype=object)
            fold_params = []
            for fold_index, (train_idx, valid_idx) in enumerate(outer_splits):
                search = _fit_tuned(name, x.iloc[train_idx], y[train_idx], groups[train_idx], N_INNER_SPLITS)
                fold_pred = search.predict(x.iloc[valid_idx])
                oof[valid_idx] = fold_pred
                fold_params.append(json.dumps(search.best_params_, sort_keys=True))
                fold_candidates[fold_index].append((search.best_score_, f"{variant}/{name}", valid_idx, fold_pred))
            key = f"{variant}/{name}"
            rows.append({"variant": variant, "model": name, **_score(y, oof),
                         "outer_params": " | ".join(fold_params)})
            predictions[key] = oof

    nested_selection = np.empty(len(y), dtype=object)
    for candidates_for_fold in fold_candidates:
        _, _, valid_idx, selected = max(candidates_for_fold, key=lambda item: item[0])
        nested_selection[valid_idx] = selected
    selection_scores = _score(y, nested_selection)
    rows.append({"variant": "nested_selection", "model": "inner_best_per_outer_fold",
                 **selection_scores, "outer_params": "model/feature config selected on inner GroupKFold"})
    predictions["nested_selection"] = nested_selection

    scores = pd.DataFrame(rows).sort_values(["f1_macro", "balanced_accuracy"], ascending=False)
    baseline = scores.loc[scores["model"].eq("baseline")].iloc[0]
    print(f"Baseline systématique HPT+LPT : F1 macro={baseline.f1_macro:.3f}, "
          f"balanced accuracy={baseline.balanced_accuracy:.3f}")
    print(scores[["variant", "model", "f1_macro", "balanced_accuracy"]].to_string(index=False, float_format="%.3f"))

    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    scores.to_csv(models_dir / "type_experiments.csv", index=False)
    predictions.to_csv(models_dir / "type_experiments_oof.csv", index=False)
    primary_summary = scores.loc[
        scores["variant"].isin(["baseline_HPT+LPT", "relatif10_sans_conditions"]),
        ["model", "f1_macro", "balanced_accuracy"],
    ].set_index("model")
    primary_summary.to_csv(models_dir / "cv_type.csv")

    train_primary_model(flights, scores, models_dir)
    return scores


def main() -> None:
    parser = argparse.ArgumentParser(description="Comparaison imbriquée des classifieurs HPT / HPT+LPT")
    parser.add_argument("--flights", type=Path, default=config.FLIGHTS_PATH)
    parser.add_argument("--models-dir", type=Path, default=config.MODELS_DIR)
    args = parser.parse_args()
    flights = pd.read_parquet(args.flights) if args.flights.suffix == ".parquet" else pd.read_csv(args.flights)
    run_experiments(flights, args.models_dir)


if __name__ == "__main__":
    main()
