"""Règle de persistance (alarme après k vols consécutifs) et seuil qui protège le pire moteur."""
import numpy as np
import pandas as pd
import pytest
from demo import make_flights

from turboai import config
from turboai.evaluate import (
    choose_threshold,
    choose_threshold_robust,
    health_metrics,
    health_per_engine,
    locked_alarm,
    persistent_alarm,
)
from turboai.predict import Predictor
from turboai.train import cross_validate, feature_columns, final_test, pick_threshold, save_model, summarize


def test_one_isolated_spike_does_not_raise_the_alarm():
    p = [.1, .6, .2, .7, .8, .1, .1]
    assert locked_alarm(p, .5, 1).tolist() == [False, True, False, True, True, False, False]  # sans persistance
    assert locked_alarm(p, .5, 2).tolist() == [False, False, False, False, True, True, True]  # 2 vols de suite, puis maintenue


def test_alarm_only_uses_the_past():
    p = np.array([.1, .1, .9, .9, .1, .1])
    a = locked_alarm(p, .5, 2)
    assert a.tolist() == locked_alarm(np.r_[p[:4], .0, .0, .0], .5, 2)[:4].tolist() + [True, True]
    assert locked_alarm(p[:4], .5, 2).tolist() == a[:4].tolist()  # couper le futur ne change rien au passé


def test_persistent_alarm_is_per_engine_and_ignores_row_order():
    df = pd.DataFrame({"unit": [1, 1, 1, 2, 2, 2], "cycle": [1, 2, 3, 1, 2, 3], "pred": [.9, .1, .1, .1, .9, .9]})
    shuffled = df.sample(frac=1, random_state=0)
    out = pd.Series(persistent_alarm(shuffled, .5, 2), index=shuffled.index).sort_index()
    assert out.tolist() == [False, False, False, False, False, True]  # le pic du moteur 1 ne passe pas ; le moteur 2 : oui


def test_health_metrics_use_the_decided_alarms_but_the_raw_auc():
    y, p = np.array([0, 0, 1, 1]), np.array([.1, .6, .4, .9])
    raw = health_metrics(y, p, .5)
    persisted = health_metrics(y, p, .5, pred=np.array([False, False, False, True]))
    assert raw["specificity"] == .5 and persisted["specificity"] == 1.0 and persisted["recall"] == .5
    assert raw["roc_auc"] == persisted["roc_auc"]


def noisy_fleet(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for unit, shift in [(1, 0.0), (2, 0.0), (3, 0.35), (4, 0.1)]:  # moteur 3 : vols sains proches de vols dégradés
        for c in range(1, 41):
            deg = int(c > 15)
            rows.append({"unit": unit, "cycle": c, "is_degraded": deg,
                         "pred": float(np.clip(0.25 + 0.45 * deg + shift * (1 - deg) + rng.normal(0, .12), 0, 1))})
    return pd.DataFrame(rows)


def per_engine_min_spec(df, t, k):
    return health_per_engine(df, t, k)["specificite"].min()


@pytest.mark.parametrize("k", [1, 2])
def test_robust_threshold_never_serves_the_worst_engine_worse_than_the_pooled_one(k):
    df = noisy_fleet()
    t_pool = (choose_threshold(df["is_degraded"], df["pred"], .85) if k == 1
              else choose_threshold_robust(df, k, .85, worst_engine=False))
    t_rob = choose_threshold_robust(df, k, .85)
    assert per_engine_min_spec(df, t_rob, k) >= per_engine_min_spec(df, t_pool, k)
    pos = df.assign(a=persistent_alarm(df, t_rob, k)).query("is_degraded == 1")["a"].mean()
    assert pos >= .85  # la contrainte de rappel reste respectée


def test_persistence_removes_false_alarms_at_the_same_threshold():
    df = noisy_fleet()
    fa1 = health_per_engine(df, .5, 1)["fausses_alertes"].sum()
    fa2 = health_per_engine(df, .5, 2)["fausses_alertes"].sum()
    assert fa2 <= fa1


def test_summarize_with_persistence_runs_and_keeps_the_baseline_untouched():
    df = make_flights()
    dev, feats = df[df.unit.isin(config.DEV_UNITS)], feature_columns(df)
    cv = cross_validate(dev, "health", ["baseline", "logreg"], feats)
    table = summarize("health", cv, .85, persistence=2, robust=True)
    assert table.loc["baseline", "threshold"] == .5 and table.loc["baseline", "specificity"] == 0
    assert 0 <= table.loc["logreg", "threshold"] <= 1
    assert pick_threshold(cv["logreg"], .85) == choose_threshold(cv["logreg"]["is_degraded"], cv["logreg"]["pred"], .85)


def test_final_test_accepts_the_persistence():
    df = make_flights()
    m = final_test(df, "health", "logreg", feature_columns(df), .5, persistence=2)
    assert 0 <= m["specificity"] <= 1


class Stub:
    """Modèle de santé factice : la probabilité est la colonne s1_mean."""
    classes_ = [0, 1]

    def predict_proba(self, X):
        p = X["s1_mean"].to_numpy(dtype=float)
        return np.c_[1 - p, p]


class ConstType:
    def predict(self, X):
        return np.array(["HPT"] * len(X))


class ConstRul:
    def predict(self, X):
        return np.full(len(X), 10.0)


def make_predictor(k):
    base = {"features": ["s1_mean"], "relative": 0, "sklearn": __import__("sklearn").__version__}
    bundles = {"health": {**base, "model": Stub(), "threshold": .5, "name": "stub", "persistence": k},
               "type": {**base, "model": ConstType(), "threshold": None, "name": "stub"},
               "rul": {**base, "model": ConstRul(), "threshold": None, "name": "stub"}}
    history = pd.DataFrame({"unit": 1, "cycle": range(1, 8), "s1_mean": [.1, .1, .9, .1, .9, .9, .9]})
    return Predictor(bundles).with_history(history)


def frame(unit, cycle, p):
    return pd.DataFrame({"unit": [unit], "cycle": [cycle], "s1_mean": [p]})


def test_predictor_waits_for_two_consecutive_flights():
    p = make_predictor(2)
    assert not p.predict_frame(frame(1, 3, .9)).is_degraded.iloc[0]   # pic isolé
    assert not p.predict_frame(frame(1, 5, .9)).is_degraded.iloc[0]   # vol 4 sain juste avant
    assert p.predict_frame(frame(1, 6, .9)).is_degraded.iloc[0]       # vols 5 et 6 de suite : alarme
    assert p.predict_frame(frame(1, 7, .2)).is_degraded.iloc[0]       # alarme maintenue même si ce vol-ci est calme
    assert p.predict_frame(frame(1, 7, .2)).degradation_probability.iloc[0] == pytest.approx(.2)  # la probabilité reste brute


def test_predictor_without_persistence_keeps_the_simple_threshold():
    p = make_predictor(1)
    assert p.predict_frame(frame(1, 3, .9)).is_degraded.iloc[0]
    assert not p.predict_frame(frame(1, 4, .1)).is_degraded.iloc[0]


def test_predictor_uses_the_request_value_for_the_current_flight():
    p = make_predictor(2)  # l'historique dit .9 au vol 6, la requête dit .1 : la requête gagne
    assert not p.predict_frame(frame(1, 6, .1)).is_degraded.iloc[0]


def test_unknown_engine_falls_back_to_the_simple_threshold():
    p = make_predictor(2)
    assert p.predict_frame(frame(99, 1, .9)).is_degraded.iloc[0]


def test_persistence_is_saved_with_the_health_model_only(tmp_path):
    df = make_flights()
    feats = feature_columns(df)
    import joblib
    save_model("health", "logreg", df, feats, .5, {}, models_dir=tmp_path, persistence=2)
    save_model("rul", "linear", df, feats, None, {}, models_dir=tmp_path, persistence=2)
    assert joblib.load(tmp_path / "health.joblib")["persistence"] == 2
    assert joblib.load(tmp_path / "rul.joblib")["persistence"] == 1
