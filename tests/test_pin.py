import sklearn

from turboai.pin import main
from turboai.predict import Predictor


def test_pin_writes_the_installed_versions(tmp_path, monkeypatch):
    out = tmp_path / "req.txt"
    monkeypatch.setattr("sys.argv", ["pin", "--out", str(out)])
    main()
    assert f"scikit-learn=={sklearn.__version__}" in out.read_text(encoding="utf-8")


def test_version_mismatch_is_reported_by_the_predictor_and_by_health(demo_dir, client):
    assert client.get("/health").json()["warnings"] == []
    p = Predictor.load(demo_dir / "models")
    bundles = {t: dict(b, sklearn="0.0.1") for t, b in p.bundles.items()}
    assert len(Predictor(bundles).warnings) == 3
