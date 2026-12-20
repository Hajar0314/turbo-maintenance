import pytest

from turboai.tracking import file_md5, log_run

mlflow = pytest.importorskip("mlflow")


def test_file_md5_matches_known_value(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("abc")
    assert file_md5(f) == "900150983cd24fb0d6963f7d28e17f72"


def test_run_records_params_metrics_and_data_version(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # les artefacts MLflow restent dans le dossier temporaire
    data = tmp_path / "flights.csv"
    data.write_text("a,b\n1,2\n")
    uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    art = tmp_path / "health.joblib"
    art.write_bytes(b"x")
    run_id = log_run("essai", {"model": "rf"}, {"recall": 0.9, "bad": float("nan")}, data, uri, artifact=art)
    run = mlflow.MlflowClient(tracking_uri=uri).get_run(run_id)
    assert run.data.params["data_md5"] == file_md5(data) and run.data.params["model"] == "rf"
    assert run.data.metrics == {"recall": 0.9}  # la valeur non finie est ignorée


def test_train_with_track_logs_cv_and_final_runs(tmp_path, monkeypatch, demo_dir):
    monkeypatch.chdir(tmp_path)
    from turboai import train
    monkeypatch.setattr(train, "MODELS_DIR", tmp_path / "models")
    uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    monkeypatch.setattr("sys.argv", ["train", "--flights", str(demo_dir / "flights.parquet"), "--tasks", "health",
                                     "--models", "baseline", "logreg", "--track", "--tracking-uri", uri, "--final"])
    train.main()
    runs = mlflow.MlflowClient(tracking_uri=uri).search_runs(
        [mlflow.MlflowClient(tracking_uri=uri).get_experiment_by_name("turboai").experiment_id])
    names = sorted(r.info.run_name for r in runs)
    assert names == ["health-baseline-cv", "health-logreg-cv", "health-logreg-final"]
    final = next(r for r in runs if r.info.run_name.endswith("final"))
    assert "test_recall" in final.data.metrics and (tmp_path / "models" / "health.joblib").exists()
