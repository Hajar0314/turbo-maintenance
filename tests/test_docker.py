"""Ces tests lisent les fichiers Docker : ils ne lancent pas Docker."""
import re

import yaml

from turboai import config

ROOT = config.ROOT
DOCKERFILE = (ROOT / "Dockerfile").read_text(encoding="utf-8")
IGNORE = {ln.strip() for ln in (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()}
COMPOSE = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))


def lines():
    return [ln.strip() for ln in DOCKERFILE.splitlines() if ln.strip() and not ln.strip().startswith("#")]


def test_dockerfile_basics():
    ls = lines()
    assert ls[0] == "FROM python:3.11-slim"
    assert any(ln.startswith("EXPOSE 8000") for ln in ls)
    assert "0.0.0.0" in ls[-1] and ls[-1].startswith("CMD [")


def test_libraries_are_installed_before_the_code():
    ls = lines()
    pip = next(i for i, ln in enumerate(ls) if ln.startswith("RUN pip install"))
    code = next(i for i, ln in enumerate(ls) if ln.startswith("COPY turboai"))
    assert pip < code


def test_container_does_not_run_as_root():
    assert any(ln.startswith("USER ") and ln != "USER root" for ln in lines())


def test_image_never_contains_secrets_models_or_data():
    copies = " ".join(ln for ln in lines() if ln.startswith("COPY"))
    assert not re.search(r"\.env|models|data|index|logs", copies)
    assert {".env", "data/", "models/", "index/", "logs/", ".venv/", ".git/", "mlflow.db"} <= IGNORE


def test_runtime_requirements_pin_exact_versions():
    reqs = (ROOT / "requirements-docker.txt").read_text(encoding="utf-8")
    for lib in ("scikit-learn", "lightgbm", "numpy", "pandas", "joblib", "mlflow"):
        assert re.search(rf"^{lib}==\d", reqs, re.M), f"{lib} doit être figé avec =="
    assert "pytest" not in reqs and "ruff" not in reqs


def test_compose_services_share_one_image():
    api, ui, mlflow = (COMPOSE["services"][name] for name in ("api", "ui", "mlflow"))
    assert api["image"] == ui["image"] and "build" in api and "build" not in ui
    assert api["image"] == mlflow["image"] and "build" not in mlflow
    assert any(port.endswith("8000:8000") for port in api["ports"])
    assert any(port.endswith("8501:8501") for port in ui["ports"])
    assert any(port.endswith("5000:5000") for port in mlflow["ports"])
    assert "./mlflow.db:/mlflow/mlflow.db" in mlflow["volumes"]
    assert mlflow["command"][0:2] == ["mlflow", "server"]
    assert "--backend-store-uri" in mlflow["command"]


def test_ui_reaches_the_api_by_service_name():
    env = COMPOSE["services"]["ui"]["environment"]
    assert env["TURBOAI_API_URL"] == "http://api:8000" and "localhost" not in env["TURBOAI_API_URL"]
    assert COMPOSE["services"]["ui"]["command"][:3] == ["python", "-m", "streamlit"]


def test_model_comes_from_a_read_only_volume():
    vols = COMPOSE["services"]["api"]["volumes"]
    assert "./models:/app/models:ro" in vols and "./data:/app/data:ro" in vols


def test_secrets_only_reach_the_api_through_env_file():
    text = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    assert COMPOSE["services"]["api"]["env_file"] == ".env" and "env_file" not in COMPOSE["services"]["ui"]
    assert "API_KEY" not in text and "*" not in COMPOSE["services"]["api"]["environment"]["TURBOAI_CORS_ORIGINS"]


def test_ui_waits_for_a_healthy_api():
    assert COMPOSE["services"]["ui"]["depends_on"]["api"]["condition"] == "service_healthy"
    assert "HEALTHCHECK" in DOCKERFILE
