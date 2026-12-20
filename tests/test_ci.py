"""Ces tests lisent le fichier de l'intégration continue."""
import re

import yaml

from turboai import config

TEXT = (config.ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
WF = yaml.safe_load(TEXT)


def steps(job):
    return WF["jobs"][job]["steps"]


def runs(job):
    return " ".join(s.get("run", "") for s in steps(job))


def test_runs_on_push_and_pull_request():
    triggers = WF.get("on") or WF.get(True)  # YAML 1.1 lit « on » comme un booléen
    assert "pull_request" in triggers and "push" in triggers


def test_tests_job_checks_style_then_tests():
    r = runs("tests")
    assert "ruff check" in r and "pytest" in r and r.index("ruff check") < r.index("pytest")


def test_python_version_matches_the_dockerfile():
    setup = next(s for s in steps("tests") if s.get("uses", "").startswith("actions/setup-python"))
    assert setup["with"]["python-version"] == "3.11"


def test_actions_are_pinned_to_a_version():
    uses = re.findall(r"uses:\s*(\S+)", TEXT)
    assert uses and all(re.search(r"@v\d+", u) for u in uses)


def test_permissions_are_minimal_and_no_secret_is_written():
    assert WF["permissions"] == {"contents": "read"}
    assert not re.search(r"secrets\.", TEXT)
    assert all(v.startswith("ci-") for v in re.findall(r"TURBOAI_API_KEY_\w+=(\S+)", TEXT))  # clés jetables de test


def test_image_job_waits_for_the_tests_and_smoke_tests_the_image():
    assert WF["jobs"]["image"]["needs"] == "tests"
    r = runs("image")
    assert "docker build" in r and "docker compose config" in r and "/health" in r and "401" in r
    assert "--retry-all-errors" in r
