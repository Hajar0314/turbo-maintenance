"""Surveillance : dérive des variables, taux d'alertes, prévu contre observé.
Règle de lecture usuelle du PSI : < 0,1 stable ; 0,1 à 0,25 à surveiller ; > 0,25 dérive marquée."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from turboai import config
from turboai.evaluate import health_metrics

EPS = 1e-4


def psi(reference, current, bins: int = 10) -> float:
    """Population Stability Index : les classes viennent des déciles de la référence."""
    ref, cur = np.asarray(reference, dtype=float), np.asarray(current, dtype=float)
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    p = np.histogram(ref, edges)[0] / len(ref) + EPS
    q = np.histogram(cur, edges)[0] / len(cur) + EPS
    return float(np.sum((q - p) * np.log(q / p)))


def drift_report(reference: pd.DataFrame, current: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """Une ligne par variable, la plus dérivée en premier."""
    rows = [{"variable": f, "psi": round(psi(reference[f], current[f]), 3)} for f in features if f in current]
    out = pd.DataFrame(rows).sort_values("psi", ascending=False, ignore_index=True)
    out["niveau"] = pd.cut(out["psi"], [-1, 0.1, 0.25, np.inf], labels=["stable", "à surveiller", "dérive"])
    return out


def read_jsonl(path: Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        return pd.DataFrame()
    return pd.DataFrame([json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()])


def predictions_features(pred: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(list(pred["features"])) if len(pred) else pd.DataFrame()


def observed_vs_predicted(pred: pd.DataFrame, truth: pd.DataFrame, threshold: float = 0.5) -> dict:
    """Pour des vols rejoués dont on connaît l'état réel : le modèle avait-il raison ?"""
    j = pred.drop_duplicates(["unit", "cycle"], keep="last").merge(
        truth[["unit", "cycle", "is_degraded", "rul"]], on=["unit", "cycle"], suffixes=("", "_reel"))
    if j.empty:
        return {"vols_compares": 0}
    out = {"vols_compares": len(j), "taux_alerte_prevu": float(j["is_degraded"].mean()),
           "taux_degrade_observe": float(j["is_degraded_reel"].mean()),
           "rul_erreur_moyenne_abs": float((j["rul"] - j["rul_reel"]).abs().mean())}
    if j["is_degraded_reel"].nunique() == 2:
        out.update(health_metrics(j["is_degraded_reel"], j["degradation_probability"], threshold))
    return out


def main() -> None:
    p = argparse.ArgumentParser(description="Suivi : dérive, alertes, prévu / observé")
    p.add_argument("--reference", type=Path, default=config.FLIGHTS_PATH, help="tableau des vols d'entraînement")
    p.add_argument("--predictions", type=Path, default=config.LOGS_DIR / "predictions.jsonl")
    p.add_argument("--models", type=Path, default=config.MODELS_DIR, help="dossier des modèles (seuil de santé enregistré)")
    p.add_argument("--decisions", type=Path, default=config.LOGS_DIR / "decisions.jsonl")
    a = p.parse_args()
    ref = pd.read_parquet(a.reference)
    pred = read_jsonl(a.predictions)
    if pred.empty:
        print("Aucune prédiction enregistrée : rien à comparer.")
        return
    from turboai.train import feature_columns
    dev = ref[config.split_roles(ref)[0]]
    print(f"{len(pred)} prédictions, taux d'alerte {pred['is_degraded'].mean():.1%}, "
          f"RUL moyenne prévue {pred['rul'].mean():.1f} vols")
    rep = drift_report(dev, predictions_features(pred), feature_columns(ref))
    print("\nDérive des variables (les 8 plus marquées) :")
    print(rep.head(8).to_string(index=False))
    health = a.models / "health.joblib"
    threshold = joblib.load(health).get("threshold") if health.exists() else None
    truth = ref[config.split_roles(ref)[1]]  # les moteurs d'entraînement ne prouvent rien : le modèle les a vus
    print(f"\nObservé contre prévu (vols rejoués, moteurs de test, seuil {threshold or 0.5:.3f}) : "
          f"{observed_vs_predicted(pred, truth, threshold or 0.5)}")
    dec = read_jsonl(a.decisions)
    if not dec.empty:
        print("\nDécisions du responsable :", dec["decision"].value_counts().to_dict())


if __name__ == "__main__":
    main()
