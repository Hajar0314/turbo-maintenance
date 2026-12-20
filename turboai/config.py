"""Réglages du projet : chemins, noms de variables, conventions de DS02."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_H5 = DATA_DIR / "N-CMAPSS_DS02-006.h5"
FLIGHTS_PATH = DATA_DIR / "flights.parquet"

# Noms utilisés si le fichier ne les fournit pas (le fichier a priorité).
DEFAULT_W = ["alt", "Mach", "TRA", "T2"]
DEFAULT_XS = ["Wf", "Nf", "Nc", "T24", "T30", "T48", "T50", "P15", "P2", "P21",
              "P24", "Ps30", "P40", "P50"]
DEFAULT_A = ["unit", "cycle", "Fc", "hs"]

# Entrées du modèle : conditions de vol (W) et capteurs physiques (X_s).
# Exclus exprès : X_v (capteurs virtuels), T (paramètres de santé), hs (étiquette).
STATS = ("mean", "std", "min", "max", "slope")

# Conditions de vol : elles décrivent le profil du vol, pas l'état du moteur. Pour le TYPE de dégradation elles ajoutent du bruit
# (validation un moteur laissé de côté, 24 moteurs, variables relatives : F1 macro 0,58 avec elles, 0,61 sans).
CONDITION_VARS = ("alt", "Mach", "TRA", "T2")

HEALTHY_VALUE = 1  # valeur de hs pour un vol sain (vérifiée par check_labels)

# Type de dégradation par moteur (voir docs/etude-de-conception.md, section 4).
MODE_BY_UNIT = {2: "HPT", 5: "HPT", 10: "HPT",
                16: "HPT+LPT", 18: "HPT+LPT", 20: "HPT+LPT",
                11: "HPT+LPT", 14: "HPT+LPT", 15: "HPT+LPT"}
DEV_UNITS = [2, 5, 10, 16, 18, 20]
TEST_UNITS = [11, 14, 15]

# Sous-jeux N-CMAPSS fusionnés dans data/flights.parquet. Les numéros de moteur se répètent d'un fichier à l'autre
# (le moteur 2 de DS01 n'est pas celui de DS02) : on les décale pour que « unit » reste unique.
# DS02 garde ses numéros (offset 0) : l'API, le rapport et les tests les utilisent tels quels.
# « mode » : type de dégradation de tous les moteurs du sous-jeu (None : voir MODE_BY_UNIT).
DATASETS = {
    "DS02": {"file": "N-CMAPSS_DS02-006.h5", "offset": 0, "mode": None},
    "DS01": {"file": "N-CMAPSS_DS01-005.h5", "offset": 1000, "mode": "HPT"},
    "DS03": {"file": "N-CMAPSS_DS03-012.h5", "offset": 3000, "mode": "HPT+LPT"},
}


def split_roles(df):
    """Masques (développement, test final). Tableau fusionné : colonne « role » ; sinon DS02 seul (DEV_UNITS / TEST_UNITS)."""
    if "role" in df.columns:
        return df["role"] == "dev", df["role"] == "test"
    return df["unit"].isin(DEV_UNITS), df["unit"].isin(TEST_UNITS)

LOGS_DIR = ROOT / "logs"
MODELS_DIR = ROOT / "models"

CORPUS_DIR = ROOT / "corpus"
INDEX_DIR = ROOT / "index"
LLM_URL = "http://localhost:11434"
LLM_MODEL = "llama3.2:3b"        # meilleur jugement manuel sur le corpus (voir §8ter)
EMBED_MODEL = "bge-m3"           # comparé à nomic-embed-text
SCORE_MIN = 0.45                 # à calibrer avec : python -m turboai.rag.evaluate --scores
