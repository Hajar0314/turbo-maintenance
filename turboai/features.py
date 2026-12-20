"""Résumé d'un vol : de milliers de mesures à une ligne de statistiques."""
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from turboai.config import STATS


def summarize_flight(x: np.ndarray) -> np.ndarray:
    """x : (n mesures, k variables) -> vecteur (k * len(STATS),), ordre variable puis statistique."""
    x = np.asarray(x, dtype=float)
    n = x.shape[0]
    if n < 2:
        slope = np.zeros(x.shape[1])
    else:
        t = np.arange(n, dtype=float)
        tc = t - t.mean()
        slope = (tc @ (x - x.mean(axis=0))) / (tc @ tc)
    stats = {"mean": x.mean(axis=0), "std": x.std(axis=0),
             "min": x.min(axis=0), "max": x.max(axis=0), "slope": slope}
    return np.column_stack([stats[s] for s in STATS]).ravel()


def feature_names(variables: list[str]) -> list[str]:
    return [f"{v}_{s}" for v in variables for s in STATS]


def add_relative(df: pd.DataFrame, feats: list[str], n_ref: int = 10) -> pd.DataFrame:
    """Chaque variable devient l'écart à la valeur habituelle DU MÊME MOTEUR : médiane de ses n_ref premiers vols en service.
    Les moteurs ont chacun leurs particularités ; la référence n'utilise que les premiers vols du moteur.
    Limite : pour ces n premiers vols eux-mêmes, la référence contient des vols qui suivent le vol courant ; en service réel,
    elle ne serait connue qu'après le n-ième vol. Même règle côté API (Predictor.reference), qui exige n vols d'historique."""
    out = df.sort_values(["unit", "cycle"]).copy()
    ref = out.groupby("unit").head(n_ref).groupby("unit")[feats].median()
    out[feats] = out[feats].to_numpy() - ref.loc[out["unit"]].to_numpy()
    return out


def add_rolling(df: pd.DataFrame, feats: list[str], k: int = 3) -> pd.DataFrame:
    """Moyenne des k derniers vols du même moteur (le vol courant compris). N'utilise que le passé : la dégradation
    est persistante, donc lisser le bruit d'un vol à l'autre aide à repérer le début de la dégradation."""
    out = df.sort_values(["unit", "cycle"]).copy()
    out[feats] = out.groupby("unit")[feats].transform(lambda s: s.rolling(k, min_periods=1).mean())
    return out


def add_temporal_trends(df: pd.DataFrame, feats: list[str], window: int = 5) -> pd.DataFrame:
    """Ajoute la pente inter-vol des dernières observations (vol courant inclus), sans regarder le futur."""
    if window < 2:
        raise ValueError("window doit être supérieur ou égal à 2.")
    out = df.sort_values(["unit", "cycle"]).copy()
    names = [f"trend_{name}" for name in feats]
    trends = np.zeros((len(out), len(feats)), dtype=float)
    for _, group in out.groupby("unit", sort=False):
        values = group[feats].to_numpy(dtype=float)
        positions = out.index.get_indexer(group.index)
        for i in range(len(group)):
            sample = values[max(0, i - window + 1):i + 1]
            t = np.arange(len(sample), dtype=float)
            centered = t - t.mean()
            denom = centered @ centered
            if denom:
                trends[positions[i]] = centered @ (sample - sample.mean(axis=0)) / denom
    out[names] = trends
    return out


def add_condition_residuals(
    df: pd.DataFrame,
    sensor_feats: list[str],
    condition_feats: list[str],
    n_ref: int = 10,
    alpha: float = 10.0,
) -> pd.DataFrame:
    """Retire aux capteurs leur réponse estimée aux conditions, ajustée sur les n_ref premiers vols du moteur.

    La régression est propre à chaque moteur et n'utilise que sa référence initiale. Ces vols de référence doivent
    être connus sains ; aucune étiquette ni aucun vol postérieur n'entre dans l'ajustement.
    """
    if n_ref < 2:
        raise ValueError("n_ref doit être supérieur ou égal à 2.")
    out = df.sort_values(["unit", "cycle"]).copy()
    for unit, group in out.groupby("unit", sort=False):
        reference = group.head(n_ref)
        if len(reference) < n_ref:
            raise ValueError(f"Moteur {unit} : {n_ref} vols de référence sont nécessaires.")
        model = make_pipeline(StandardScaler(), Ridge(alpha=alpha))
        model.fit(reference[condition_feats], reference[sensor_feats])
        predicted = np.asarray(model.predict(group[condition_feats])).reshape(len(group), len(sensor_feats))
        centered = reference[sensor_feats].median().to_numpy(dtype=float)
        out.loc[group.index, sensor_feats] = group[sensor_feats].to_numpy(dtype=float) - predicted + centered
    return out
