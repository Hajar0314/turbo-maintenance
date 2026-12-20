"""Entraînement : validation en laissant un moteur de côté à tour de rôle, puis test final (une seule fois)."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import roc_auc_score

from turboai import config
from turboai.evaluate import (
    choose_threshold,
    choose_threshold_robust,
    health_metrics,
    health_per_engine,
    persistent_alarm,
    rmse,
    rul_metrics,
    type_metrics,
)
from turboai.features import add_relative, add_rolling
from turboai.models import available, make_model
from turboai.tracking import DEFAULT_URI

META = {"split", "dataset", "role", "unit", "cycle", "Fc", "hs", "hs_variable", "rul", "n_samples", "is_degraded", "mode"}
MAIN_METRIC = {"health": ("specificity", True), "type": ("f1_macro", True), "rul": ("rmse", False)}
MODELS_DIR = config.MODELS_DIR


def feature_columns(df: pd.DataFrame, with_cycle: bool = False, task: str | None = None,
                    keep_conditions: bool = False) -> list[str]:
    """Colonnes d'entrée. Pour la tâche « type », les conditions de vol (config.CONDITION_VARS) sont retirées :
    seuls les capteurs du moteur renseignent sur le module dégradé (sauf keep_conditions)."""
    cols = [c for c in df.columns if c not in META and pd.api.types.is_numeric_dtype(df[c])]
    if task == "type" and not keep_conditions:
        cols = [c for c in cols if c.rsplit("_", 1)[0] not in config.CONDITION_VARS]
    return cols + (["cycle"] if with_cycle else [])


def fit_predict(task, name, train, test, feats):
    """Entraîne sur `train`, prédit sur `test` : probabilité (health), classe (type) ou RUL."""
    model = make_model(task, name)
    if task == "rul" and name == "baseline":
        return model.fit(train).predict(test)
    if task == "health":
        model.fit(train[feats], train["is_degraded"])
        classes = list(model.classes_)
        return model.predict_proba(test[feats])[:, classes.index(1)] if 1 in classes else np.zeros(len(test))
    if task == "type":
        d = train[train.is_degraded == 1]
        return model.fit(d[feats], d["mode"]).predict(test[feats])
    return model.fit(train[feats], train["rul"]).predict(test[feats])


def eval_rows(task, df):
    return df[df.is_degraded == 1] if task == "type" else df


def target(task, df):
    return {"health": df["is_degraded"], "type": df["mode"], "rul": df["rul"]}[task]


def cross_validate(dev: pd.DataFrame, task: str, names: list[str], feats: list[str]) -> dict:
    """Un moteur de développement est mis de côté à tour de rôle. Renvoie, par modèle, les prédictions hors apprentissage."""
    out = {}
    for name in names:
        parts = []
        for unit in sorted(dev["unit"].unique()):
            train, test = dev[dev.unit != unit], eval_rows(task, dev[dev.unit == unit])
            if len(test):
                parts.append(test.assign(pred=fit_predict(task, name, train, test, feats)))
        out[name] = pd.concat(parts)
    return out


def score(task, res: pd.DataFrame, threshold=None, persistence: int = 1) -> dict:
    y = target(task, res)
    if task == "health":
        pred = persistent_alarm(res, threshold, persistence) if persistence > 1 else None
        return health_metrics(y, res["pred"], threshold, pred)
    if task == "type":
        return type_metrics(y, res["pred"])
    return rul_metrics(y, res["pred"], res["is_degraded"])


def pick_threshold(res: pd.DataFrame, min_recall: float, persistence: int = 1, robust: bool = False) -> float:
    """Seuil de santé d'un modèle. Sans persistance ni option robuste : l'ancien réglage (spécificité groupée)."""
    if persistence <= 1 and not robust:
        return choose_threshold(res["is_degraded"], res["pred"], min_recall)
    return choose_threshold_robust(res, persistence, min_recall, worst_engine=robust)


def summarize(task, cv: dict, min_recall: float, persistence: int = 1, robust: bool = False) -> pd.DataFrame:
    """persistence : vols consécutifs au-dessus du seuil avant d'alerter (1 = sans). robust : seuil qui protège le pire moteur."""
    rows = {}
    for name, res in cv.items():
        t, k = None, 1
        if task == "health":  # la baseline garde le seuil 0,5 : « classe majoritaire », sans réglage ni persistance
            t, k = (0.5, 1) if name == "baseline" else (pick_threshold(res, min_recall, persistence, robust), persistence)
        rows[name] = score(task, res, t, k)
    return pd.DataFrame(rows).T


def per_unit(task: str, cv: dict) -> pd.DataFrame:
    """Un résultat par moteur laissé de côté : un moteur difficile change beaucoup les scores moyens."""
    def one(g):
        if task == "health":
            return roc_auc_score(g["is_degraded"], g["pred"]) if g["is_degraded"].nunique() == 2 else np.nan
        if task == "type":
            return float((g["mode"] == g["pred"]).mean())
        return rmse(g["rul"], g["pred"])
    return pd.DataFrame({name: res.groupby("unit").apply(one, include_groups=False) for name, res in cv.items()})


def vote_by_engine(cv_type: dict, k: int = 10) -> pd.DataFrame:
    """Le type est une propriété du MOTEUR : on vote sur ses k premiers vols dégradés (1 = bon type, 0 = mauvais)."""
    rows = {}
    for name, res in cv_type.items():
        out = {}
        for unit, g in res.sort_values("cycle").groupby("unit"):
            first = g.head(k)
            out[unit] = int(first["pred"].mode().iloc[0] == g["mode"].iloc[0])
        rows[name] = out
    return pd.DataFrame(rows)


def best_model(task, table: pd.DataFrame) -> str:
    metric, higher = MAIN_METRIC[task]
    candidates = table.drop(index="baseline", errors="ignore")
    return candidates[metric].idxmax() if higher else candidates[metric].idxmin()


def final_test(df, task, name, feats, threshold, persistence: int = 1):
    """À lancer une seule fois : entraîne sur tout le développement, mesure sur les moteurs de test."""
    dev_mask, test_mask = config.split_roles(df)
    dev, test = df[dev_mask], eval_rows(task, df[test_mask])
    pred = fit_predict(task, name, dev, test, feats)
    return score(task, test.assign(pred=pred), threshold, persistence)


def save_model(task, name, df, feats, threshold, metrics, models_dir=None, relative=0, persistence=1):
    dev = df[config.split_roles(df)[0]]
    model = make_model(task, name)
    if task == "rul" and name == "baseline":
        model.fit(dev)
    elif task == "type":
        d = dev[dev.is_degraded == 1]
        model.fit(d[feats], d["mode"])
    else:
        model.fit(dev[feats], target(task, dev))
    models_dir = Path(models_dir or MODELS_DIR)
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": feats, "threshold": threshold, "name": name,
                 "task": task, "relative": relative, "persistence": persistence if task == "health" else 1,
                 "sklearn": sklearn.__version__}, models_dir / f"{task}.joblib")
    return metrics


def relative_for(task, args) -> int:
    """Nombre de vols de référence réellement appliqué à cette tâche (0 = variables brutes)."""
    tasks = args.relative_for if args.relative_for is not None else ["health", "type", "rul"]
    return args.relative if args.relative and task in tasks else 0


def track_cv(task, table, args, feats) -> None:
    from turboai.tracking import log_run
    for name, row in table.iterrows():
        run_id = log_run(f"{task}-{name}-cv", {"task": task, "model": name, "validation": "un moteur laissé de côté",
                                               "with_cycle": task in args.cycle_for, "min_recall": args.min_recall,
                                               "relative": relative_for(task, args), "rolling": args.rolling,
                                               "persistence": args.persistence if task == "health" else 1,
                                               "n_features": len(feats)},
                         row.to_dict(), args.flights, args.tracking_uri, tags={"etape": "validation"})
        print(f"Run MLflow : {run_id}")


def track_final(task, name, metrics, args, feats) -> None:
    from turboai.tracking import log_run
    m = {f"test_{k}": v for k, v in metrics.items() if k != "model"}
    run_id = log_run(f"{task}-{name}-final", {"task": task, "model": name, "with_cycle": task in args.cycle_for,
                                              "relative": relative_for(task, args), "rolling": args.rolling,
                                              "n_features": len(feats)},
                     m, args.flights, args.tracking_uri, artifact=MODELS_DIR / f"{task}.joblib",
                     tags={"etape": "test final"})
    print(f"Run MLflow (test final) : {run_id}")


def main() -> None:
    p = argparse.ArgumentParser(description="Entraînement et évaluation de TurboAI")
    p.add_argument("--flights", type=Path, default=config.FLIGHTS_PATH)
    p.add_argument("--tasks", nargs="+", default=["health", "type", "rul"])
    p.add_argument("--models", nargs="+", default=None, help="par défaut : tous les modèles disponibles")
    p.add_argument("--cycle-for", nargs="*", choices=["health", "type", "rul"], default=[], metavar="TACHE",
                   help="tâches pour lesquelles on ajoute le nombre de vols effectués (déconseillé pour health : voir docs)")
    p.add_argument("--rolling", type=int, default=0, metavar="K",
                   help="moyenne mobile sur les K derniers vols du moteur (passé seulement)")
    p.add_argument("--relative", type=int, default=0, metavar="N",
                   help="variables relatives au moteur (écart à la médiane de ses N premiers vols)")
    p.add_argument("--relative-for", nargs="*", choices=["health", "type", "rul"], default=None, metavar="TACHE",
                   help="tâches concernées par --relative (par défaut : toutes)")
    p.add_argument("--type-keep-conditions", action="store_true",
                   help="type : garder les variables de conditions de vol (alt, Mach, TRA, T2), retirées par défaut")
    p.add_argument("--vote-k", type=int, default=10, help="nombre de vols dégradés pour le vote du type par moteur")
    p.add_argument("--min-recall", type=float, default=0.85)
    p.add_argument("--persistence", type=int, default=2, metavar="K",
                   help="santé : alerter après K vols consécutifs au-dessus du seuil, l'alarme restant levée (1 = sans)")
    p.add_argument("--pooled-threshold", action="store_true",
                   help="santé : seuil réglé sur tous les vols groupés (ancien réglage), sans protéger le pire moteur")
    p.add_argument("--final", action="store_true", help="mesure sur les moteurs de test (une seule fois)")
    p.add_argument("--track", action="store_true", help="enregistre chaque modèle comme un run MLflow")
    p.add_argument("--tracking-uri", default=DEFAULT_URI)
    args = p.parse_args()

    df = pd.read_parquet(args.flights) if args.flights.suffix == ".parquet" else pd.read_csv(args.flights)
    base = feature_columns(df)
    if args.rolling > 1 and args.final:
        raise SystemExit("--final avec --rolling : l'API n'est pas adaptée à la moyenne mobile. "
                         "Elle n'a pas amélioré les résultats : ne l'utilisez pas pour le test final.")
    rel_tasks = set(args.relative_for if args.relative_for is not None else ["health", "type", "rul"]) if args.relative else set()
    if args.relative and df.sort_values(["unit", "cycle"]).groupby("unit").head(args.relative)["is_degraded"].any():
        print(f"ATTENTION : des vols dégradés figurent parmi les {args.relative} premiers vols d'un moteur.")
    print(f"Réglages : variables relatives={args.relative or 'non'} (tâches : {', '.join(sorted(rel_tasks)) or '-'}), "
          f"moyenne mobile={args.rolling or 'non'}, "
          f"nombre de vols ajouté pour : {', '.join(args.cycle_for) or 'aucune tâche'}")
    df_raw = df
    if "health" in args.cycle_for:
        print("ATTENTION : le nombre de vols est un raccourci pour la santé : en développement les moteurs ont tous "
              "15 ou 16 vols sains, alors que les moteurs de test en ont 18, 35 et 23. Score probablement trompeur.")
    dev_mask, test_mask = config.split_roles(df)
    print(f"{int(dev_mask.sum())} vols de développement ({df[dev_mask].unit.nunique()} moteurs), "
          f"{int(test_mask.sum())} vols de test final ({df[test_mask].unit.nunique()} moteurs), {len(base)} variables")
    if "dataset" in df.columns:
        print(df.drop_duplicates("unit").groupby(["dataset", "role"]).size().unstack(fill_value=0).to_string())
    if args.final and not test_mask.any():
        raise SystemExit("--final : aucun moteur de test dans le tableau (colonne « role » ou TEST_UNITS).")
    MODELS_DIR.mkdir(exist_ok=True)
    final = {}
    for task in args.tasks:
        names = args.models or available(task)
        feats = feature_columns(df_raw, task in args.cycle_for, task, args.type_keep_conditions)
        rel = args.relative if task in rel_tasks else 0
        if task == "type" and not rel:
            print("ATTENTION : le type sans variables relatives (--relative N, et « type » dans --relative-for) reste au niveau "
                  "du hasard en validation (F1 macro 0,42 contre 0,58 avec). Les moteurs ont chacun leurs particularités.")
        df = add_relative(df_raw, base, rel) if rel else df_raw  # df : les données telles que CETTE tâche les voit
        if args.rolling > 1:
            df = add_rolling(df, base, args.rolling)
        dev = df[config.split_roles(df)[0]]
        cv = cross_validate(dev, task, names, feats)
        table = summarize(task, cv, args.min_recall, args.persistence, not args.pooled_threshold)
        print(f"\n=== {task} : un moteur laissé de côté à tour de rôle ===")
        print(table.round(3).to_string())
        if args.final:  # un essai exploratoire ne doit pas écraser les tableaux du modèle enregistré
            table.to_csv(MODELS_DIR / f"cv_{task}.csv")
        label = {"health": "ROC-AUC", "type": "part de vols au bon type", "rul": "RMSE"}[task]
        print(f"--- {task} par moteur ({label}) ---")
        print(per_unit(task, cv).round(3).to_string())
        if task == "health" and len(table.drop(index="baseline", errors="ignore")):
            top = best_model(task, table)
            print(f"--- santé par moteur au seuil choisi pour {top} (persistance {args.persistence}, "
                  f"seuil {'groupé' if args.pooled_threshold else 'protégeant le pire moteur'}) ---")
            print(health_per_engine(cv[top], table.loc[top, "threshold"], args.persistence).round(3).to_string())
        if task == "type":
            print(f"--- type par moteur, vote sur ses {args.vote_k} premiers vols dégradés (1 = bon type) ---")
            print(vote_by_engine(cv, args.vote_k).to_string())
        if args.track:
            track_cv(task, table, args, feats)
        if args.final:
            name = best_model(task, table)
            thr = table.loc[name, "threshold"] if task == "health" else None
            k = args.persistence if task == "health" else 1
            final[task] = {"model": name, **final_test(df, task, name, feats, thr, k)}
            if task == "health":
                final[task]["persistence"] = k
            save_model(task, name, df, feats, thr, final[task], relative=rel, persistence=k)
            if args.track:
                track_final(task, name, final[task], args, feats)
            print(f"--> test final ({name}) : {final[task]}")
    if args.final:
        path = MODELS_DIR / "metrics.json"
        previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        path.write_text(json.dumps({**previous, **final}, indent=2), encoding="utf-8")  # garde les tâches non relancées


if __name__ == "__main__":
    main()
