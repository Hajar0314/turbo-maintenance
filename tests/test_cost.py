import joblib
import pandas as pd

from turboai.cost import appliquer, meilleur_seuil, tableau_des_couts

RES = pd.DataFrame({"unit": [1, 1, 1, 1, 1, 1], "cycle": [1, 2, 3, 4, 5, 6],
                    "is_degraded": [0, 0, 0, 1, 1, 1], "pred": [0.1, 0.6, 0.7, 0.3, 0.7, 0.9]})


def test_couts_comptent_les_vols_sains_faussement_alertes():
    t = tableau_des_couts(RES, [0.5, 0.8], cout_fausse=1, cout_retard=5)
    assert t["vols_sains_faussement_alertes"].tolist() == [2, 0]
    assert t["vols_en_retard"].tolist() == [1, 2]
    assert t["cout"].tolist() == [7, 10]


def test_choix_respecte_rappel_et_specificite_minimaux():
    t = pd.DataFrame({
        "seuil": [0.4, 0.5, 0.6],
        "rappel": [0.90, 0.84, 0.90],
        "specificite": [0.79, 0.90, 0.80],
        "cout": [0, 1, 2],
    })
    assert meilleur_seuil(t, rappel_min=0.85, specificite_min=0.80) == 0.6


def test_aucun_seuil_admissible_si_specificite_trop_basse():
    t = pd.DataFrame({"seuil": [0.4], "rappel": [0.90], "specificite": [0.79], "cout": [0]})
    assert meilleur_seuil(t) is None


def test_appliquer_garde_la_premiere_sauvegarde(tmp_path):
    path = tmp_path / "health.joblib"
    joblib.dump({"threshold": 0.5, "name": "logreg"}, path)
    appliquer(path, 0.3)
    sauvegarde = appliquer(path, 0.2)
    assert joblib.load(path)["threshold"] == 0.2
    assert joblib.load(sauvegarde)["threshold"] == 0.5
