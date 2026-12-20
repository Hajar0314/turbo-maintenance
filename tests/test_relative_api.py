"""Variables relatives au moteur : la référence vient de l'historique des vols, côté serveur."""
import json

import pytest
from conftest import H, configure
from demo import make_flights
from fastapi.testclient import TestClient

from turboai import config
from turboai.api.main import create_app
from turboai.features import add_relative
from turboai.predict import Predictor
from turboai.train import feature_columns, save_model


@pytest.fixture
def rel_env(tmp_path):
    df = make_flights()
    df.to_parquet(tmp_path / "flights.parquet", index=False)
    base = feature_columns(df)
    rel = add_relative(df, base, 10)
    save_model("health", "logreg", df, base, 0.5, {}, models_dir=tmp_path / "models")
    save_model("type", "logreg", df, base, None, {}, models_dir=tmp_path / "models")
    save_model("rul", "linear", rel, base + ["cycle"], None, {}, models_dir=tmp_path / "models", relative=10)
    return tmp_path, df, rel, base


def raw_body(df, base, unit=14, cycle=30):
    r = df[(df.unit == unit) & (df.cycle == cycle)].iloc[0]
    return {"unit": unit, "cycle": cycle, "features": {c: float(r[c]) for c in base}}


def test_api_applies_the_engine_reference_to_the_rul_model(rel_env, monkeypatch):
    d, df, rel, base = rel_env
    configure(monkeypatch, d / "models", d / "flights.parquet", d / "logs")
    row = rel[(rel.unit == 14) & (rel.cycle == 30)]
    import joblib
    b = joblib.load(d / "models" / "rul.joblib")
    expected = max(0.0, float(b["model"].predict(row[b["features"]])[0]))
    with TestClient(create_app()) as c:
        r = c.post("/v1/predict", json=raw_body(df, base), headers=H("technicien"))
        assert r.status_code == 200 and r.json()["rul_flights"] == pytest.approx(round(expected, 1), abs=0.051)


def test_unknown_engine_has_no_reference_and_gets_422(rel_env, monkeypatch):
    d, df, _, base = rel_env
    configure(monkeypatch, d / "models", d / "flights.parquet", d / "logs")
    with TestClient(create_app()) as c:
        r = c.post("/v1/predict", json=raw_body(df, base) | {"unit": 99}, headers=H("technicien"))
        assert r.status_code == 422 and "historique" in r.json()["detail"]


def test_engine_with_too_few_flights_has_no_reference(rel_env):
    d, df, _, _ = rel_env
    p = Predictor.load(d / "models")
    p.with_history(df[(df.unit != 14) | (df.cycle <= 5)])  # le moteur 14 n'a que 5 vols connus
    assert 14 not in p.reference(10, feature_columns(df)).index and 2 in p.reference(10, feature_columns(df)).index


def test_predictor_rebuilds_causal_type_trend_features_from_history():
    import pandas as pd
    import sklearn

    from turboai.features import add_relative, add_temporal_trends

    df = make_flights()
    history = df[(df.unit == 2) & (df.cycle <= 20)]
    row = df[(df.unit == 2) & (df.cycle == 21)]
    bundle = {"features": ["s1_mean", "trend_s1_mean"], "source_features": ["s1_mean"],
              "sensor_features": ["s1_mean"], "relative": 10, "type_transform": "trend", "temporal_trend": 5}
    predictor = Predictor({"health": {"features": [], "sklearn": sklearn.__version__}}, history)
    actual = predictor._inputs(row, bundle)
    combined = pd.concat([history, row], ignore_index=True)
    expected = add_temporal_trends(add_relative(combined, ["s1_mean"], 10), ["s1_mean"], 5)
    pd.testing.assert_frame_equal(actual.reset_index(drop=True), expected.tail(1)[bundle["features"]].reset_index(drop=True))


def test_fleet_works_with_relative_models(rel_env, monkeypatch):
    d, _, _, _ = rel_env
    configure(monkeypatch, d / "models", d / "flights.parquet", d / "logs")
    with TestClient(create_app()) as c:
        r = c.get("/v1/fleet?cycle=30", headers=H("responsable"))
        assert r.status_code == 200 and {i["unit"] for i in r.json()} == set(config.TEST_UNITS)
        assert json.dumps(r.json())
