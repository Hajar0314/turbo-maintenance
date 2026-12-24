import joblib
import pandas as pd

from turboai.cost import appliquer, meilleur_seuil, tableau_des_couts

RES = pd.DataFrame({"unit": [1, 1, 1, 1], "cycle": [1, 2, 3, 4],
                    "is_degraded": [0, 0, 1, 1], "pred": [0.1, 0.6, 0.7, 0.9]})


def test_couts_comptes_par_seuil():
    t = tableau_des_couts(RES, [0.5, 0.8], cout_fausse=1, cout_retard=5)
    assert t["moteurs_fausse_alerte"].tolist() == [1, 0]
    assert t["vols_en_retard"].tolist() == [0, 1]
    assert t["cout"].tolist() == [1, 5]


def test_choix_respecte_le_rappel_minimal():
    t = tableau_des_couts(RES, [0.5, 0.65, 0.8])
    assert meilleur_seuil(t, rappel_min=0.85) == 0.65


def test_aucun_seuil_admissible():
    assert meilleur_seuil(tableau_des_couts(RES, [0.95]), rappel_min=0.85) is None


def test_appliquer_garde_la_premiere_sauvegarde(tmp_path):
    path = tmp_path / "health.joblib"
    joblib.dump({"threshold": 0.5, "name": "logreg"}, path)
    appliquer(path, 0.3)
    sauvegarde = appliquer(path, 0.2)
    assert joblib.load(path)["threshold"] == 0.2
    assert joblib.load(sauvegarde)["threshold"] == 0.5
