"""Explications du modèle de santé et vocabulaire des capteurs.

Le modèle de santé est une régression logistique (standardisation + coefficients). Pour un tel modèle, la part de chaque
variable dans le score est exacte : coefficient × (valeur - moyenne d'entraînement) / écart-type. C'est la valeur SHAP
d'un modèle linéaire, sans bibliothèque supplémentaire. Si le modèle n'est pas linéaire, on n'explique rien."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

LEXIQUE = {"Wf": "Débit de carburant", "Nf": "Régime soufflante", "Nc": "Régime compresseur",
           "T24": "Température sortie compresseur BP", "T30": "Température sortie compresseur HP",
           "T48": "Température sortie turbine HP", "T50": "Température sortie turbine BP",
           "P2": "Pression entrée soufflante", "P15": "Pression conduit de dérivation", "P21": "Pression sortie soufflante",
           "P24": "Pression sortie compresseur BP", "Ps30": "Pression statique sortie compresseur HP",
           "P40": "Pression chambre de combustion", "P50": "Pression sortie turbine BP",
           "alt": "Altitude", "Mach": "Mach", "TRA": "Manette de poussée", "T2": "Température entrée"}
STATS = {"mean": "moyenne", "std": "écart-type", "min": "minimum", "max": "maximum", "slope": "pente"}
FAMILIES = {"Conditions de vol": ("alt", "Mach", "TRA", "T2"), "Températures": ("T24", "T30", "T48", "T50"),
            "Pressions": ("P2", "P15", "P21", "P24", "Ps30", "P40", "P50"), "Régimes": ("Nf", "Nc"),
            "Carburant": ("Wf",)}


def split(variable: str) -> tuple[str, str]:
    base, _, stat = variable.rpartition("_")
    return (base, stat) if stat in STATS else (variable, "")


def nice(variable: str) -> str:
    base, stat = split(variable)
    return f"{base} · {STATS[stat]}" if stat else base


def describe(variable: str) -> str:
    base, stat = split(variable)
    return f"{LEXIQUE.get(base, base)}, {STATS.get(stat, '')}".strip(", ")


def family(variable: str) -> str:
    base = split(variable)[0]
    return next((f for f, names in FAMILIES.items() if base in names), "Autres")


def load_health(models_dir: str | Path):
    """Renvoie (colonnes, moyennes, écarts-types, coefficients) ou None si le modèle est absent ou non linéaire."""
    p = Path(models_dir) / "health.joblib"
    if not p.exists():
        return None
    try:
        b = joblib.load(p)
        steps = b["model"].named_steps
        sc, lr = steps["standardscaler"], steps["logisticregression"]
        if b.get("relative") or list(lr.classes_) != [0, 1]:
            return None
        return b["features"], sc.mean_, np.where(sc.scale_ == 0, 1.0, sc.scale_), lr.coef_[0]
    except Exception:  # noqa: BLE001 - pas de modèle lisible = pas d'explication, jamais de plantage
        return None


def contributions(expl, frame: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par vol, une colonne par variable : contribution au score de dégradation (échelle log-odds)."""
    feats, mean, scale, coef = expl
    x = frame[feats].to_numpy(dtype=float)
    return pd.DataFrame((x - mean) / scale * coef, index=frame.index, columns=feats)


def top(contrib_row: pd.Series, n: int = 8) -> pd.DataFrame:
    s = contrib_row.reindex(contrib_row.abs().sort_values(ascending=False).index).head(n)
    return pd.DataFrame({"variable": s.index, "contribution": s.values})


def sentence(rows: pd.DataFrame) -> str:
    """Phrase construite à partir des vraies contributions, sans causalité."""
    sign = rows["contribution"] > 0
    up = [describe(v).lower() for v in rows.loc[sign, "variable"].head(3)]
    down = [describe(v).lower() for v in rows.loc[~sign, "variable"].head(2)]
    out = []
    if up:
        out.append("Ce qui pousse le plus le score vers la dégradation : " + " ; ".join(up) + ".")
    if down:
        out.append("Ce qui le ramène vers un moteur sain : " + " ; ".join(down) + ".")
    out.append("Ce sont les contributions du modèle, pas des causes mécaniques démontrées.")
    return " ".join(out)
