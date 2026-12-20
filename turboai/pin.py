"""Fige dans requirements-docker.txt les versions EXACTES de l'environnement qui a entraîné le modèle.
Un modèle se relit avec la version de scikit-learn qui l'a écrit : l'image Docker doit donc utiliser les mêmes."""
import argparse
from importlib.metadata import version
from pathlib import Path

from turboai import config

PACKAGES = ["numpy", "pandas", "pyarrow", "scikit-learn", "lightgbm", "joblib",
            "fastapi", "uvicorn[standard]", "httpx", "streamlit", "mlflow"]
HEADER = "# Généré par : python -m turboai.pin  (versions de l'environnement qui a entraîné le modèle)\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=config.ROOT / "requirements-docker.txt")
    a = p.parse_args()
    lines = [f"{name}=={version(name.split('[')[0])}" for name in PACKAGES]
    a.out.write_text(HEADER + "\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} versions écrites dans {a.out}")


if __name__ == "__main__":
    main()
