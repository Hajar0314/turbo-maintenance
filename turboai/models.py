"""Fabriques de modèles. « baseline » = la méthode la plus simple de la section 5 de la conception."""
import numpy as np
from sklearn.cross_decomposition import PLSRegression
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

try:
    from lightgbm import LGBMClassifier, LGBMRegressor
except ImportError:  # LightGBM est facultatif
    LGBMClassifier = LGBMRegressor = None

SEED = 0


class MeanLifeBaseline:
    """RUL = durée de vie moyenne des moteurs d'entraînement - nombre de vols déjà effectués."""

    def fit(self, df):
        self.mean_life_ = df.groupby("unit")["cycle"].max().mean()
        return self

    def predict(self, df):
        return np.clip(self.mean_life_ - df["cycle"].to_numpy(), 0, None)


class PLS1D(PLSRegression):
    """PLS (régression sur quelques composantes) : sortie à une dimension, durée restante jamais négative.
    Avec 90 variables corrélées et peu de moteurs, quelques composantes résistent mieux au bruit que la régression linéaire."""

    def predict(self, X, copy=True):
        return np.clip(np.ravel(super().predict(X, copy=copy)), 0, None)


def available(task: str) -> list[str]:
    names = (["baseline", "linear", "ridge", "pls", "rf"] if task == "rul"
             else ["baseline", "logreg", "logreg_reg", "rf"])
    if task == "type":
        names.insert(-1, "svm")
    return names + (["lgbm"] if LGBMClassifier is not None else [])


def make_model(task: str, name: str):
    """task : 'health', 'type' ou 'rul'."""
    clf = task in ("health", "type")
    if name == "baseline":
        if task == "type":  # la classe majoritaire change d'un pli à l'autre : elle donnerait 0 (voir docs)
            return DummyClassifier(strategy="stratified", random_state=SEED)
        return DummyClassifier(strategy="most_frequent") if clf else MeanLifeBaseline()
    if name in ("logreg", "linear"):
        core = (LogisticRegression(max_iter=3000, class_weight="balanced") if clf else LinearRegression())
        return make_pipeline(StandardScaler(), core)
    if name == "logreg_reg" and clf:  # très régularisée (C = 0,01) : peu de moteurs, beaucoup de variables corrélées
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=3000, class_weight="balanced"))
    if name == "svm" and task == "type":
        return make_pipeline(StandardScaler(), SVC(C=1.0, class_weight="balanced", random_state=SEED))
    if name == "pls" and not clf:
        return make_pipeline(StandardScaler(), PLS1D(n_components=5))
    if name == "ridge" and not clf:  # régularisée : 90 variables corrélées, 446 lignes
        return make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    if name == "rf":
        return (RandomForestClassifier(300, class_weight="balanced", n_jobs=-1, random_state=SEED) if clf
                else RandomForestRegressor(300, n_jobs=-1, random_state=SEED))
    if name == "lgbm" and LGBMClassifier is not None:
        kw = dict(n_estimators=300, learning_rate=0.05, num_leaves=15, random_state=SEED, verbose=-1)
        return LGBMClassifier(class_weight="balanced", **kw) if clf else LGBMRegressor(**kw)
    raise ValueError(f"Modèle inconnu ou indisponible : {name}")
