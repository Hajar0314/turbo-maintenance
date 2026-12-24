"""Comportement du modèle. Les trois premiers tests utilisent les données de démonstration,
le dernier le vrai modèle (ignoré s'il est absent, comme en CI)."""
import joblib
import pandas as pd
import pytest
from conftest import H

from turboai import config
from turboai.cost import RAPPEL_MIN, SPECIFICITE_MIN, tableau_des_couts
from turboai.train import cross_validate


def proba(client, body):
    r = client.post("/v1/predict", json=body, headers=H("technicien"))
    assert r.status_code == 200
    return r.json()["degradation_probability"]


def vol(demo_dir, degrade):
    df = pd.read_parquet(demo_dir / "flights.parquet")
    row = df[(df.unit == 14) & (df.is_degraded == degrade)].sort_values("cycle")
    row = row.iloc[-1 if degrade else 0]
    feats = joblib.load(demo_dir / "models" / "health.joblib")["features"]
    return {"unit": 14, "cycle": int(row["cycle"]), "features": {c: float(row[c]) for c in feats}}


def test_direction_un_vol_degrade_a_une_probabilite_plus_forte(client, demo_dir):
    assert proba(client, vol(demo_dir, 1)) > proba(client, vol(demo_dir, 0))


def test_invariance_a_l_ordre_des_variables(client):
    inverse = {**client.body, "features": dict(reversed(list(client.body["features"].items())))}
    assert proba(client, inverse) == pytest.approx(proba(client, client.body))


def test_un_vol_tres_degrade_depasse_le_seuil(client, demo_dir):
    seuil = joblib.load(demo_dir / "models" / "health.joblib")["threshold"]
    assert proba(client, vol(demo_dir, 1)) >= seuil


def test_qualite_minimale_du_vrai_modele():
    path = config.MODELS_DIR / "health.joblib"
    if not path.exists() or not config.FLIGHTS_PATH.exists():
        pytest.skip("vrai modèle ou vraies données absents")
    b = joblib.load(path)
    df = pd.read_parquet(config.FLIGHTS_PATH)
    dev = df[config.split_roles(df)[0]]
    res = cross_validate(dev, "health", [b["name"]], b["features"])[b["name"]]
    table = tableau_des_couts(res, [b["threshold"]], int(b.get("persistence", 1)))
    assert table["rappel"].iloc[0] >= RAPPEL_MIN
    assert table["specificite"].iloc[0] >= SPECIFICITE_MIN
