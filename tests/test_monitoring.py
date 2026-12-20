import json

import numpy as np
import pandas as pd
import pytest
from conftest import KEYS, H
from demo import make_flights

from turboai.monitoring import drift_report, observed_vs_predicted, predictions_features, psi, read_jsonl

RNG = np.random.default_rng(0)


def test_psi_is_small_for_the_same_distribution_and_large_for_a_shift():
    ref = RNG.normal(0, 1, 2000)
    assert psi(ref, RNG.normal(0, 1, 2000)) < 0.1
    assert psi(ref, RNG.normal(2, 1, 2000)) > 0.25
    assert psi(np.ones(100), np.ones(100)) == 0.0


def test_drift_report_ranks_the_shifted_variable_first():
    ref = pd.DataFrame({"a": RNG.normal(size=1000), "b": RNG.normal(size=1000)})
    cur = pd.DataFrame({"a": RNG.normal(size=500), "b": RNG.normal(3, 1, 500)})
    rep = drift_report(ref, cur, ["a", "b"])
    assert rep.iloc[0]["variable"] == "b" and rep.iloc[0]["niveau"] == "dérive" and rep.iloc[1]["niveau"] == "stable"


def test_observed_vs_predicted_on_replayed_flights():
    truth = make_flights()
    t = truth[truth.unit == 14].head(40)
    pred = pd.DataFrame({"unit": t.unit, "cycle": t.cycle, "is_degraded": t.is_degraded.astype(bool),
                         "degradation_probability": t.is_degraded * 0.9 + 0.05, "rul": t.rul + 2})
    m = observed_vs_predicted(pred, truth)
    assert m["vols_compares"] == 40 and m["recall"] == 1.0 and m["precision"] == 1.0
    assert m["rul_erreur_moyenne_abs"] == pytest.approx(2.0)
    assert observed_vs_predicted(pred.assign(unit=99), truth) == {"vols_compares": 0}


def test_predict_writes_a_log_without_secrets(client):
    r = client.post("/v1/predict", json=client.body, headers=H("technicien"))
    assert r.status_code == 200
    raw = (client.logs / "predictions.jsonl").read_text(encoding="utf-8")
    assert not any(k in raw for k in KEYS.values())
    df = read_jsonl(client.logs / "predictions.jsonl")
    assert len(df) == 1 and set(predictions_features(df).columns) == set(client.body["features"])
    assert json.loads(raw)["unit"] == client.body["unit"]


def test_a_rejected_request_is_not_logged(client):
    client.post("/v1/predict", json=client.body)  # sans clé : 401
    assert not (client.logs / "predictions.jsonl").exists()
