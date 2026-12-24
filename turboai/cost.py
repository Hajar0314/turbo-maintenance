"""Seuil d'alerte santé choisi par le coût des erreurs.

Mesure sur la validation « un moteur laissé de côté », moteurs de développement seulement : le test final n'est jamais lu.
    python -m turboai.cost                 affiche le tableau des seuils, ne modifie rien
    python -m turboai.cost --apply         enregistre le seuil retenu dans models/health.joblib (ancien fichier sauvegardé)
"""
import argparse
import shutil
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from turboai import config
from turboai.evaluate import persistent_alarm
from turboai.train import cross_validate

# Coûts relatifs : HYPOTHÈSES à valider et à justifier dans l'ADR 003.
COUT_FAUSSE_ALERTE = 1.0  # par vol sain faussement alerté
COUT_RETARD = 5.0         # par vol dégradé passé sans alerte
RAPPEL_MIN = 0.85
SPECIFICITE_MIN = 0.80


def tableau_des_couts(res: pd.DataFrame, seuils, k: int = 1, cout_fausse: float = COUT_FAUSSE_ALERTE,
                      cout_retard: float = COUT_RETARD) -> pd.DataFrame:
    """res : colonnes unit, cycle, is_degraded, pred (probabilité hors apprentissage)."""
    degrade = res["is_degraded"].to_numpy() == 1
    lignes = []
    for t in seuils:
        alarme = persistent_alarm(res, t, k)
        fausses = int((~degrade & alarme).sum())
        retard = int((degrade & ~alarme).sum())
        lignes.append({"seuil": float(t),
                       "rappel": float(alarme[degrade].mean()) if degrade.any() else 0.0,
                       "specificite": float(1 - alarme[~degrade].mean()) if (~degrade).any() else 0.0,
                       "vols_sains_faussement_alertes": fausses, "vols_en_retard": retard,
                       "cout": fausses * cout_fausse + retard * cout_retard})
    return pd.DataFrame(lignes)


def meilleur_seuil(table: pd.DataFrame, rappel_min: float = RAPPEL_MIN,
                   specificite_min: float = SPECIFICITE_MIN) -> float | None:
    """Le moins cher satisfaisant rappel et spécificité minimaux; à coût égal, le plus haut."""
    admis = table[(table["rappel"] >= rappel_min) & (table["specificite"] >= specificite_min)]
    if admis.empty:
        return None
    return float(admis.sort_values(["cout", "seuil"], ascending=[True, False]).iloc[0]["seuil"])


def appliquer(path: Path, seuil: float) -> Path:
    """Change seulement le seuil du modèle enregistré, sans réentraîner. Renvoie le chemin de la sauvegarde."""
    sauvegarde = path.with_name(path.name + ".bak")
    if not sauvegarde.exists():  # ne jamais écraser la toute première version
        shutil.copy2(path, sauvegarde)
    bundle = joblib.load(path)
    bundle["threshold"] = float(seuil)
    joblib.dump(bundle, path)
    return sauvegarde


def main() -> None:
    p = argparse.ArgumentParser(description="Seuil santé choisi par le coût")
    p.add_argument("--flights", type=Path, default=config.FLIGHTS_PATH)
    p.add_argument("--models", type=Path, default=config.MODELS_DIR)
    p.add_argument("--cout-fausse", type=float, default=COUT_FAUSSE_ALERTE)
    p.add_argument("--cout-retard", type=float, default=COUT_RETARD)
    p.add_argument("--rappel-min", type=float, default=RAPPEL_MIN)
    p.add_argument("--apply", action="store_true", help="enregistre le seuil retenu dans health.joblib")
    a = p.parse_args()

    path = a.models / "health.joblib"
    if not path.exists() or not a.flights.exists():
        raise SystemExit(f"Il faut {path} et {a.flights}.")
    b = joblib.load(path)
    if b.get("relative"):
        raise SystemExit("Modèle santé à variables relatives : ce script ne le gère pas.")
    df = pd.read_parquet(a.flights)
    dev = df[config.split_roles(df)[0]]
    res = cross_validate(dev, "health", [b["name"]], b["features"])[b["name"]]
    k = int(b.get("persistence", 1))
    actuel = 0.5 if b["threshold"] is None else float(b["threshold"])

    seuils = sorted({*np.round(np.arange(0.05, 1.0, 0.05), 2).tolist(), actuel})
    table = tableau_des_couts(res, seuils, k, a.cout_fausse, a.cout_retard)
    print(f"Modèle {b['name']}, persistance {k}, seuil actuel {actuel:.4f}")
    print(table.round(4).to_string(index=False))
    choix = meilleur_seuil(table, a.rappel_min)
    if choix is None:
        raise SystemExit(f"Aucun seuil n'atteint un rappel de {a.rappel_min} et une spécificité de {SPECIFICITE_MIN}.")
    print(f"\nSeuil retenu : {choix:.4f}")
    if a.apply:
        print(f"Seuil enregistré. Sauvegarde : {appliquer(path, choix)}. Relancez l'API.")


if __name__ == "__main__":
    main()
