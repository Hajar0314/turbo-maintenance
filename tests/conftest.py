import json

import pytest
from demo import make_flights
from fakes import FakeLLM, fake_embed
from fastapi.testclient import TestClient

from turboai import config
from turboai.api.main import create_app
from turboai.rag.index import build_index
from turboai.train import feature_columns, save_model

KEYS = {"technicien": "key-tech", "responsable": "key-resp", "administrateur": "key-admin"}


@pytest.fixture(scope="session")
def demo_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("demo")
    df = make_flights()
    df.to_parquet(d / "flights.parquet", index=False)
    feats = feature_columns(df)
    for task, name in [("health", "logreg"), ("type", "logreg"), ("rul", "linear")]:
        save_model(task, name, df, feats, 0.5 if task == "health" else None, {}, models_dir=d / "models")
    (d / "request.json").write_text(json.dumps(
        {"unit": 14, "cycle": 30, "features": {c: float(df[(df.unit == 14) & (df.cycle == 30)][c].iloc[0]) for c in feats}}))
    return d


def configure(monkeypatch, models_dir, fleet_path, logs_dir, origins="http://localhost:8501", index_dir=None):
    for role, var in [("technicien", "TURBOAI_API_KEY_TECHNICIEN"), ("responsable", "TURBOAI_API_KEY_RESPONSABLE"),
                      ("administrateur", "TURBOAI_API_KEY_ADMIN")]:
        monkeypatch.setenv(var, KEYS[role])
    monkeypatch.setenv("TURBOAI_CORS_ORIGINS", origins)
    monkeypatch.setenv("TURBOAI_MODELS_DIR", str(models_dir))
    monkeypatch.setenv("TURBOAI_FLEET_PATH", str(fleet_path))
    monkeypatch.setenv("TURBOAI_LOGS_DIR", str(logs_dir))
    monkeypatch.setenv("TURBOAI_INDEX_DIR", str(index_dir or logs_dir / "index"))
    monkeypatch.setenv("TURBOAI_CORPUS_DIR", str(config.CORPUS_DIR))
    monkeypatch.setenv("TURBOAI_SCORE_MIN", "0.2")


@pytest.fixture
def client(demo_dir, tmp_path, monkeypatch):
    configure(monkeypatch, demo_dir / "models", demo_dir / "flights.parquet", tmp_path / "logs")
    with TestClient(create_app()) as c:
        c.logs = tmp_path / "logs"
        c.body = json.loads((demo_dir / "request.json").read_text())
        yield c


@pytest.fixture
def client_no_model(demo_dir, tmp_path, monkeypatch):
    configure(monkeypatch, tmp_path / "vide", demo_dir / "flights.parquet", tmp_path / "logs")
    with TestClient(create_app()) as c:
        c.body = json.loads((demo_dir / "request.json").read_text())
        yield c


def H(role):
    return {"X-API-Key": KEYS[role]}


@pytest.fixture
def rag_client(demo_dir, tmp_path, monkeypatch):
    configure(monkeypatch, demo_dir / "models", demo_dir / "flights.parquet", tmp_path / "logs", index_dir=tmp_path / "index")
    build_index(config.CORPUS_DIR, fake_embed, tmp_path / "index")
    llm = FakeLLM()
    with TestClient(create_app(llm=llm, embed=fake_embed)) as c:
        c.llm = llm
        yield c


@pytest.fixture
def rag_client_no_index(demo_dir, tmp_path, monkeypatch):
    configure(monkeypatch, demo_dir / "models", demo_dir / "flights.parquet", tmp_path / "logs", index_dir=tmp_path / "vide")
    with TestClient(create_app(llm=FakeLLM(), embed=fake_embed)) as c:
        yield c
