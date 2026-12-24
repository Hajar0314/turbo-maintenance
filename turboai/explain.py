"""Explications du modèle de santé (régression logistique) : base + somme des contributions = logit.

    python -m turboai.explain    importance globale (coefficients et permutation, moteurs de développement)
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from turboai import config


def from_bundle(bundle: dict):
    """(colonnes, moyennes, écarts-types, coefficients, base) ou None si le modèle n'est pas explicable."""
    try:
        steps = bundle["model"].named_steps
        sc, lr = steps["standardscaler"], steps["logisticregression"]
        if bundle.get("relative") or list(lr.classes_) != [0, 1]:
            return None
        scale = np.where(sc.scale_ == 0, 1.0, sc.scale_)
        return bundle["features"], sc.mean_, scale, lr.coef_[0], float(lr.intercept_[0])
    except Exception:  # noqa: BLE001 - modèle non linéaire : pas d'explication, jamais de plantage
        return None


def load_health(models_dir: str | Path):
    p = Path(models_dir) / "health.joblib"
    if not p.exists():
        return None
    try:
        return from_bundle(joblib.load(p))
    except Exception:  # noqa: BLE001 - fichier illisible
        return None


def contributions(expl, frame: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par vol, une colonne par variable : contribution au logit."""
    feats, mean, scale, coef = expl[:4]
    x = frame[feats].to_numpy(dtype=float)
    return pd.DataFrame((x - mean) / scale * coef, index=frame.index, columns=feats)


def main() -> None:
    path = config.MODELS_DIR / "health.joblib"
    if not path.exists() or not config.FLIGHTS_PATH.exists():
        raise SystemExit(f"Il faut {path} et {config.FLIGHTS_PATH}.")
    b = joblib.load(path)
    expl = from_bundle(b)
    if expl is None:
        raise SystemExit("Modèle santé non explicable (non linéaire ou à variables relatives).")
    df = pd.read_parquet(config.FLIGHTS_PATH)
    dev = df[config.split_roles(df)[0]]  # jamais le test final
    perm = permutation_importance(b["model"], dev[expl[0]], dev["is_degraded"], scoring="average_precision",
                                  n_repeats=5, random_state=0)
    table = pd.DataFrame({"variable": expl[0], "coefficient": expl[3], "permutation": perm.importances_mean})
    print("Sur les données d'apprentissage : décrit le modèle, ne mesure pas sa généralisation.")
    print(table.sort_values("permutation", ascending=False).head(15).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
