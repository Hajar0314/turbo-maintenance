import json

import pytest
from conftest import KEYS, H, configure
from fastapi.testclient import TestClient

from turboai.api.main import create_app


def test_health_is_public(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["model_loaded"] is True


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "faux"}])
def test_missing_or_wrong_key_is_401(client, headers):
    assert client.post("/v1/predict", json=client.body, headers=headers).status_code == 401


def test_key_is_checked_before_data(client):
    assert client.post("/v1/predict", json={"unit": 999}).status_code == 401


@pytest.mark.parametrize("role", ["technicien", "responsable", "administrateur"])
def test_predict_for_every_role(client, role):
    r = client.post("/v1/predict", json=client.body, headers=H(role))
    assert r.status_code == 200
    d = r.json()
    assert set(d) >= {"is_degraded", "degradation_probability", "mode", "rul_flights", "notice"}
    assert d["mode"] in {"sain", "HPT", "HPT+LPT"} and d["rul_flights"] >= 0


def test_keys_never_appear_in_responses(client):
    text = client.post("/v1/predict", json=client.body, headers=H("technicien")).text + client.get("/health").text
    assert not any(k in text for k in KEYS.values())


@pytest.mark.parametrize("change", [
    lambda b: b.update(cycle=0),
    lambda b: b.update(unit="abc"),
    lambda b: b.update(extra=1),
    lambda b: b["features"].update(s1_mean=1e12),
    lambda b: b["features"].pop("s1_mean"),
    lambda b: b["features"].update(inconnu=1.0),
])
def test_invalid_input_is_422(client, change):
    body = json.loads(json.dumps(client.body))
    change(body)
    assert client.post("/v1/predict", json=body, headers=H("technicien")).status_code == 422


def test_no_model_is_503(client_no_model):
    r = client_no_model.post("/v1/predict", json=client_no_model.body, headers=H("technicien"))
    assert r.status_code == 503 and "train" in r.json()["detail"]
    assert client_no_model.get("/health").json()["model_loaded"] is False


def test_fleet_needs_responsable(client):
    assert client.get("/v1/fleet", headers=H("technicien")).status_code == 403
    r = client.get("/v1/fleet?cycle=30", headers=H("responsable"))
    assert r.status_code == 200 and {i["unit"] for i in r.json()} == {11, 14, 15}
    assert all(i["cycle"] <= 30 for i in r.json())
    keys = [(not i["is_degraded"], i["rul_flights"]) for i in r.json()]
    assert keys == sorted(keys)


def test_decisions_are_role_protected_and_logged(client):
    body = {"unit": 14, "cycle": 30, "decision": "inspecter", "comment": "vibration élevée"}
    assert client.post("/v1/decisions", json=body, headers=H("technicien")).status_code == 403
    assert client.post("/v1/decisions", json=body, headers=H("responsable")).status_code == 201
    line = json.loads((client.logs / "decisions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert line["decision"] == "inspecter" and line["role"] == "responsable"
    assert not any(k in json.dumps(line) for k in KEYS.values())
    assert client.post("/v1/decisions", json={**body, "decision": "ignorer"}, headers=H("responsable")).status_code == 422


def test_cors_allows_listed_origin_only(client):
    ok = client.options("/v1/predict", headers={"Origin": "http://localhost:8501",
                                                "Access-Control-Request-Method": "POST"})
    bad = client.options("/v1/predict", headers={"Origin": "http://evil.example",
                                                 "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:8501"
    assert "access-control-allow-origin" not in bad.headers


def test_wildcard_cors_is_refused(demo_dir, tmp_path, monkeypatch):
    configure(monkeypatch, demo_dir / "models", demo_dir / "flights.parquet", tmp_path, origins="*")
    with pytest.raises(RuntimeError):
        create_app()


def test_unconfigured_keys_give_500(demo_dir, tmp_path, monkeypatch):
    configure(monkeypatch, demo_dir / "models", demo_dir / "flights.parquet", tmp_path)
    monkeypatch.setenv("TURBOAI_API_KEY_ADMIN", "changez-moi")
    with TestClient(create_app()) as c:
        assert c.post("/v1/predict", json={"unit": 1}, headers=H("technicien")).status_code == 500


@pytest.mark.parametrize("cycle", [0, -5, 2001])
def test_fleet_refuses_out_of_range_cycle(client, cycle):
    assert client.get("/v1/fleet", params={"cycle": cycle}, headers=H("responsable")).status_code == 422


def test_fleet_before_any_flight_is_empty_not_500(client, demo_dir):
    import pandas as pd
    first = int(pd.read_parquet(demo_dir / "flights.parquet")["cycle"].min())
    if first > 1:
        r = client.get("/v1/fleet", params={"cycle": first - 1}, headers=H("responsable"))
        assert r.status_code == 200 and r.json() == []


def test_decision_for_unknown_engine_or_flight_is_422(client):
    ok = {"unit": 14, "cycle": 5, "decision": "inspecter", "comment": ""}
    assert client.post("/v1/decisions", json=ok, headers=H("responsable")).status_code == 201
    for bad in ({"unit": 99}, {"cycle": 1999}):
        r = client.post("/v1/decisions", json={**ok, **bad}, headers=H("responsable"))
        assert r.status_code == 422 and "absent du tableau" in r.json()["detail"]
