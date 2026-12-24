import math

import pytest
from conftest import H


def test_explain_redonne_la_probabilite_de_predict(client):
    p = client.post("/v1/predict", json=client.body, headers=H("technicien")).json()
    e = client.post("/v1/explain", json=client.body, headers=H("technicien"))
    assert e.status_code == 200
    e = e.json()
    logit = e["base"] + sum(c["contribution"] for c in e["contributions"])
    assert 1 / (1 + math.exp(-logit)) == pytest.approx(p["degradation_probability"], abs=1e-4)
    tailles = [abs(c["contribution"]) for c in e["contributions"]]
    assert tailles == sorted(tailles, reverse=True)


def test_explain_refuse_sans_cle(client):
    assert client.post("/v1/explain", json=client.body).status_code == 401


def test_explain_sans_modele(client_no_model):
    assert client_no_model.post("/v1/explain", json=client_no_model.body, headers=H("technicien")).status_code == 503


def test_explain_variable_inconnue(client):
    body = {**client.body, "features": {**client.body["features"], "inconnue": 1.0}}
    assert client.post("/v1/explain", json=body, headers=H("technicien")).status_code == 422
