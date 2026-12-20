"""Chargement des modèles entraînés et prédiction d'un ou plusieurs vols."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from turboai import config
from turboai.evaluate import locked_alarm
from turboai.features import add_condition_residuals, add_relative, add_temporal_trends

TASKS = ("health", "type", "rul")


class Predictor:
    def __init__(self, bundles: dict, history: pd.DataFrame | None = None):
        self.bundles = bundles
        self.history = history
        self._refs: dict = {}
        self._hist_proba: dict = {}
        self.features = bundles["health"]["features"]
        self.warnings = [f"Modèle « {t} » écrit avec scikit-learn {b['sklearn']}, version installée : {sklearn.__version__}"
                         for t, b in bundles.items() if b.get("sklearn") != sklearn.__version__]

    @classmethod
    def load(cls, models_dir: Path):
        """Renvoie None si un des trois modèles manque (l'API répond alors 503)."""
        paths = {t: Path(models_dir) / f"{t}.joblib" for t in TASKS}
        if not all(p.exists() for p in paths.values()):
            return None
        return cls({t: joblib.load(p) for t, p in paths.items()})

    def with_history(self, history: pd.DataFrame):
        """Historique des vols de tous les moteurs : sert à calculer la référence de chaque moteur."""
        self.history, self._refs, self._hist_proba = history, {}, {}
        return self

    def reference(self, n: int, cols: list[str]) -> pd.DataFrame:
        """Médiane des n premiers vols de chaque moteur. Les moteurs qui n'ont pas n vols n'ont pas de référence."""
        key = (n, tuple(cols))
        if key not in self._refs:
            if self.history is None:
                raise KeyError("historique des vols absent : impossible de calculer la référence des moteurs")
            first = self.history.sort_values(["unit", "cycle"]).groupby("unit").head(n).groupby("unit")
            self._refs[key] = first[list(cols)].median()[first.size() >= n]
        return self._refs[key]

    def _inputs(self, df: pd.DataFrame, bundle: dict) -> pd.DataFrame:
        feats, n = bundle["features"], bundle.get("relative", 0)
        transform = bundle.get("type_transform", "none")
        if transform in {"trend", "residual_relative"}:
            if self.history is None:
                raise KeyError(f"historique du moteur absent : impossible d'appliquer la transformation « {transform} »")
            combined = pd.concat([self.history, df], ignore_index=True)
            combined = combined.drop_duplicates(["unit", "cycle"], keep="last")
            source = bundle["source_features"]
            sensors = bundle["sensor_features"]
            if bundle.get("condition_residuals"):
                conditions = [f"{name}_mean" for name in config.CONDITION_VARS]
                combined = add_condition_residuals(combined, sensors, conditions, n_ref=n)
            if n:
                relative_features = sensors if bundle.get("condition_residuals") else source
                combined = add_relative(combined, relative_features, n)
            if transform == "trend":
                combined = add_temporal_trends(combined, sensors, bundle["temporal_trend"])
            indexed = combined.set_index(["unit", "cycle"])
            request_index = pd.MultiIndex.from_frame(df[["unit", "cycle"]])
            result = indexed.loc[request_index, feats].copy()
            result.index = df.index
            return result
        if not n:
            return df[feats]
        cols = [c for c in feats if c != "cycle"]
        ref = self.reference(n, cols)
        missing = sorted(set(df["unit"]) - set(ref.index))
        if missing:
            raise KeyError(f"historique insuffisant pour le moteur {missing} : {n} vols de référence sont nécessaires")
        x = df[feats].copy()
        x[cols] = x[cols].to_numpy() - ref.loc[df["unit"], cols].to_numpy()
        return x

    def _health_proba(self, df: pd.DataFrame, bundle: dict) -> np.ndarray:
        classes = list(bundle["model"].classes_)
        if 1 not in classes:
            return np.zeros(len(df))
        return bundle["model"].predict_proba(self._inputs(df, bundle))[:, classes.index(1)]

    def _past_probabilities(self, unit, bundle: dict) -> pd.Series | None:
        """Probabilité de dégradation de chaque vol connu du moteur (index : numéro de vol), ou None sans historique."""
        if unit not in self._hist_proba:
            rows = None if self.history is None else self.history[self.history["unit"] == unit].sort_values("cycle")
            known = None
            if rows is not None and not rows.empty:
                try:
                    known = pd.Series(self._health_proba(rows, bundle), index=rows["cycle"].to_numpy())
                except KeyError:  # référence du moteur introuvable : pas de règle de persistance possible
                    known = None
            self._hist_proba[unit] = known
        return self._hist_proba[unit]

    def _alarms(self, df: pd.DataFrame, proba: np.ndarray, bundle: dict) -> np.ndarray:
        """Alarme de santé. Persistance k >= 2 : k vols consécutifs au-dessus du seuil (vols passés lus dans l'historique,
        vol courant pris dans la requête), alarme ensuite maintenue.
        Moteur absent de l'historique : seuil simple, sans persistance."""
        threshold = 0.5 if bundle["threshold"] is None else bundle["threshold"]
        k = int(bundle.get("persistence", 1))
        alarm = proba >= threshold
        if k <= 1:
            return alarm
        units, cycles = df["unit"].to_numpy(), df["cycle"].to_numpy()
        for unit in np.unique(units):
            known = self._past_probabilities(unit, bundle)
            if known is None:
                continue
            idx = np.flatnonzero(units == unit)
            now = pd.Series(proba[idx], index=cycles[idx])
            series = pd.concat([known[~known.index.isin(now.index)], now]).sort_index()
            series = series[~series.index.duplicated(keep="last")]
            locked = pd.Series(locked_alarm(series.to_numpy(), threshold, k), index=series.index)
            alarm[idx] = locked.reindex(cycles[idx]).to_numpy()
        return alarm

    def versions(self) -> dict:
        return {t: b["name"] for t, b in self.bundles.items()}

    def predict_frame(self, df: pd.DataFrame) -> pd.DataFrame:
        h, ty, ru = (self.bundles[t] for t in TASKS)
        proba = self._health_proba(df, h)
        out = pd.DataFrame(index=df.index)
        out["degradation_probability"] = proba
        out["is_degraded"] = self._alarms(df, proba, h)
        out["mode"] = "sain"
        deg = out["is_degraded"].to_numpy()
        if deg.any():
            out.loc[deg, "mode"] = ty["model"].predict(self._inputs(df, ty).loc[deg])
        rul_in = df if ru["name"] == "baseline" else self._inputs(df, ru)
        out["rul"] = np.clip(ru["model"].predict(rul_in), 0, None)
        return out


def main() -> None:
    """Affiche le corps JSON d'une requête /v1/predict pour un vol du tableau (pratique pour curl)."""
    p = argparse.ArgumentParser()
    p.add_argument("--flights", type=Path, default=config.FLIGHTS_PATH)
    p.add_argument("--unit", type=int, required=True)
    p.add_argument("--cycle", type=int, required=True)
    a = p.parse_args()
    from turboai.train import feature_columns
    df = pd.read_parquet(a.flights)
    row = df[(df.unit == a.unit) & (df.cycle == a.cycle)].iloc[0]
    print(json.dumps({"unit": a.unit, "cycle": a.cycle,
                      "features": {c: float(row[c]) for c in feature_columns(df)}}))


if __name__ == "__main__":
    main()
