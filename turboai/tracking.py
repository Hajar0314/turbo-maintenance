"""Suivi des entraînements avec MLflow : chaque entraînement devient un « run » relié à la version des données."""
import hashlib
import math
import os
from pathlib import Path

EXPERIMENT = "turboai"
DEFAULT_URI = os.getenv("TURBOAI_TRACKING_URI", "http://127.0.0.1:5000")


def file_md5(path: Path) -> str:
    """Empreinte du fichier : la même valeur que celle écrite par DVC dans le fichier .dvc."""
    h = hashlib.md5()
    with open(path, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def log_run(run_name: str, params: dict, metrics: dict, data_path: Path, tracking_uri: str = DEFAULT_URI,
            artifact: Path | None = None, tags: dict | None = None) -> str:
    """Enregistre un run et renvoie son identifiant. MLflow est importé ici : il reste facultatif."""
    import mlflow
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.log_params({**params, "data_md5": file_md5(Path(data_path))})
        mlflow.log_metrics({k: float(v) for k, v in metrics.items()
                            if isinstance(v, int | float) and math.isfinite(v)})
        if tags:
            mlflow.set_tags(tags)
        if artifact is not None and Path(artifact).exists():
            mlflow.log_artifact(str(artifact))
        return run.info.run_id
