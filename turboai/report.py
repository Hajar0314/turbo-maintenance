"""Rapport du test final, moteur par moteur, à partir des modèles enregistrés (models/*.joblib).
Ne réentraîne rien et ne change aucun réglage : il décrit ce que les modèles ont fait sur les moteurs de test."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from turboai import config
from turboai.evaluate import choose_threshold, health_metrics, rmse
from turboai.predict import Predictor


def build_report(models_dir: Path = config.MODELS_DIR, flights_path: Path = config.FLIGHTS_PATH) -> dict:
    df = pd.read_parquet(flights_path)
    p = Predictor.load(models_dir)
    if p is None:
        raise SystemExit("Modèles introuvables : lancez d'abord python -m turboai.train --final")
    p.with_history(df)
    dev_mask, test_mask = config.split_roles(df)
    test = df[test_mask].sort_values(["unit", "cycle"]).reset_index(drop=True)
    pred = p.predict_frame(test)
    t = pd.concat([test[["unit", "cycle", "is_degraded", "mode", "rul"]].rename(
        columns={"is_degraded": "deg", "mode": "mode_reel", "rul": "rul_reel"}), pred], axis=1)

    health, kind, rul = [], [], []
    mean_life = df[dev_mask].groupby("unit")["cycle"].max().mean()
    t["rul_baseline"] = np.clip(mean_life - t["cycle"], 0, None)
    for unit, g in t.groupby("unit"):
        pos, neg = g[g.deg == 1], g[g.deg == 0]
        fa = neg[neg["is_degraded"]]
        onset = pos["cycle"].min()
        health.append({"moteur": unit, "vols_sains": len(neg), "vols_degrades": len(pos),
                       "rappel": pos["is_degraded"].mean(), "specificite": 1 - neg["is_degraded"].mean(),
                       "roc_auc": roc_auc_score(g["deg"], g["degradation_probability"]),
                       "fausses_alertes": len(fa), "dont_5_vols_avant_le_debut": int(((onset - fa["cycle"]) <= 5).sum())})
        kind.append({"moteur": unit, "vols_degrades": len(pos),
                     "part_bien_classes": float((pos["mode"] == pos["mode_reel"]).mean())})
        rul.append({"moteur": unit, "rmse_modele": rmse(g["rul_reel"], g["rul"]),
                    "biais_modele": float((g["rul"] - g["rul_reel"]).mean()),
                    "rmse_baseline": rmse(g["rul_reel"], g["rul_baseline"]),
                    "biais_baseline": float((g["rul_baseline"] - g["rul_reel"]).mean())})
    rul.append({"moteur": "tous", "rmse_modele": rmse(t["rul_reel"], t["rul"]),
                "biais_modele": float((t["rul"] - t["rul_reel"]).mean()),
                "rmse_baseline": rmse(t["rul_reel"], t["rul_baseline"]),
                "biais_baseline": float((t["rul_baseline"] - t["rul_reel"]).mean())})
    # Analyse a posteriori, SANS lien avec la sélection du modèle : quel compromis les scores permettaient-ils ?
    thr = choose_threshold(t["deg"], t["degradation_probability"], 0.85)
    posthoc = health_metrics(t["deg"], t["degradation_probability"], thr)
    return {"sante": pd.DataFrame(health), "type": pd.DataFrame(kind), "rul": pd.DataFrame(rul),
            "posthoc": posthoc, "vie_moyenne_developpement": mean_life}


def main() -> None:
    a = argparse.ArgumentParser(description="Rapport du test final, moteur par moteur")
    a.add_argument("--models", type=Path, default=config.MODELS_DIR)
    a.add_argument("--flights", type=Path, default=config.FLIGHTS_PATH)
    args = a.parse_args()
    r = build_report(args.models, args.flights)
    print("=== Santé, au seuil enregistré avec le modèle ===")
    print(r["sante"].round(3).to_string(index=False))
    print("\n=== Type de dégradation (tous les moteurs de test sont HPT+LPT) ===")
    print(r["type"].round(3).to_string(index=False))
    print(f"\n=== Durée restante (baseline : {r['vie_moyenne_developpement']:.1f} vols de vie moyenne - vols effectués) ===")
    print(r["rul"].round(2).to_string(index=False))
    ph = r["posthoc"]
    print("\nAnalyse a posteriori (ne sert à choisir aucun réglage) : avec un seuil réglé sur le test pour un rappel de 0,85,")
    print(f"spécificité {ph['specificity']:.3f}, précision {ph['precision']:.3f}, ROC-AUC {ph['roc_auc']:.3f}")


if __name__ == "__main__":
    main()
