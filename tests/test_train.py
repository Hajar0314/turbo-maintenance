import numpy as np
import pytest
from demo import make_flights

from turboai import config
from turboai.evaluate import choose_threshold, nasa_score
from turboai.train import best_model, cross_validate, feature_columns, final_test, summarize


def test_nasa_score_penalizes_optimistic_more():
    assert nasa_score([10], [20]) > nasa_score([10], [0])


def test_threshold_maximizes_specificity_under_the_recall_constraint():
    from turboai.evaluate import health_metrics, specificity
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    p = np.array([.1, .2, .3, .6, .5, .7, .8, .9])
    t = choose_threshold(y, p, 0.75)
    m = health_metrics(y, p, t)
    assert t == 0.7  # rappel 3/4 (>= 0,75) et aucun vol sain signalé
    assert m["recall"] == 0.75 and m["specificity"] == specificity(y, p >= t) == 1.0


def test_flag_everything_is_a_bad_model_with_a_majority_of_degraded_flights():
    from turboai.evaluate import health_metrics
    y = np.array([1] * 8 + [0] * 2)
    m = health_metrics(y, np.ones(10), 0.5)  # signale tout
    assert m["recall"] == 1.0 and m["specificity"] == 0.0 and m["balanced_accuracy"] == 0.5


def test_threshold_respects_recall():
    y = np.array([0, 0, 0, 1, 1, 1, 1])
    p = np.array([.1, .2, .6, .5, .7, .8, .9])
    t = choose_threshold(y, p, 0.75)
    assert ((p >= t) & (y == 1)).sum() / y.sum() >= 0.75


def test_features_exclude_labels_and_metadata():
    cols = feature_columns(make_flights())
    assert cols == ["s1_mean", "s2_mean", "s3_mean"]
    assert "cycle" in feature_columns(make_flights(), with_cycle=True)


@pytest.mark.parametrize("task,metric", [("health", "pr_auc"), ("type", "f1_macro"), ("rul", "rmse")])
def test_cv_beats_baseline_on_demo_data(task, metric):
    df = make_flights()
    dev, feats = df[df.unit.isin(config.DEV_UNITS)], feature_columns(df)
    table = summarize(task, cross_validate(dev, task, ["baseline", "rf"], feats), 0.85)
    b, r = table.loc["baseline", metric], table.loc["rf", metric]
    assert (r < b) if metric == "rmse" else (r >= b)
    assert best_model(task, table) == "rf"


def test_cv_never_uses_the_test_units():
    df = make_flights()
    dev = df[df.unit.isin(config.DEV_UNITS)]
    cv = cross_validate(dev, "health", ["logreg"], feature_columns(df))
    assert set(cv["logreg"]["unit"]) == set(config.DEV_UNITS)


def test_final_test_runs_on_test_units_only():
    df = make_flights()
    m = final_test(df, "rul", "rf", feature_columns(df), None)
    assert m["rmse"] >= 0


def test_relative_features_remove_the_engine_offset():
    from turboai.features import add_relative
    df = make_flights()
    df["s2_mean"] = df["s2_mean"] + df["unit"] * 100  # chaque moteur a son décalage propre
    rel = add_relative(df, ["s2_mean"], n_ref=10)
    assert abs(rel.groupby("unit")["s2_mean"].median().mean()) < 1  # décalage retiré
    assert rel.groupby("unit").head(10).groupby("unit")["s2_mean"].median().abs().max() < 1e-9


def test_relative_features_use_only_the_first_flights_of_each_engine():
    from turboai.features import add_relative
    df = make_flights()
    changed = df.copy()
    changed.loc[(changed.unit == 2) & (changed.cycle > 10), "s1_mean"] += 1000  # le futur ne change pas la référence
    a, b = add_relative(df, ["s1_mean"], 10), add_relative(changed, ["s1_mean"], 10)
    first = a[(a.unit == 2) & (a.cycle <= 10)]["s1_mean"].to_numpy()
    assert (first == b[(b.unit == 2) & (b.cycle <= 10)]["s1_mean"].to_numpy()).all()


def test_per_unit_and_vote_tables():
    from turboai.train import per_unit, vote_by_engine
    df = make_flights()
    dev, feats = df[df.unit.isin(config.DEV_UNITS)], feature_columns(df)
    for task in ("health", "type", "rul"):
        cv = cross_validate(dev, task, ["baseline", "rf"], feats)
        t = per_unit(task, cv)
        assert list(t.index) == sorted(config.DEV_UNITS) and list(t.columns) == ["baseline", "rf"]
    v = vote_by_engine(cross_validate(dev, "type", ["rf"], feats), k=10)
    assert set(v["rf"]) <= {0, 1} and len(v) == 6


def test_type_baseline_is_chance_level_not_the_unstable_majority_class():
    from turboai.models import make_model
    assert make_model("type", "baseline").strategy == "stratified"


def test_train_main_with_relative_runs(tmp_path, monkeypatch, demo_dir, capsys):
    from turboai import train
    monkeypatch.setattr(train, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr("sys.argv", ["train", "--flights", str(demo_dir / "flights.parquet"), "--tasks", "type",
                                     "--models", "baseline", "rf", "--relative", "10"])
    train.main()
    out = capsys.readouterr().out
    assert "variables relatives=10" in out and "vote sur ses" in out and "ATTENTION" not in out


def test_relative_for_limits_the_transformation_and_final_stores_it(tmp_path, monkeypatch, demo_dir, capsys):
    import joblib

    from turboai import train
    monkeypatch.setattr(train, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr("sys.argv", ["train", "--flights", str(demo_dir / "flights.parquet"), "--tasks", "health", "rul",
                                     "--models", "baseline", "linear", "logreg", "--relative", "10",
                                     "--relative-for", "rul", "--cycle-for", "rul", "--final"])
    train.main()
    assert "tâches : rul" in capsys.readouterr().out
    assert joblib.load(tmp_path / "models" / "rul.joblib")["relative"] == 10
    assert joblib.load(tmp_path / "models" / "health.joblib")["relative"] == 0
    assert "cycle" in joblib.load(tmp_path / "models" / "rul.joblib")["features"]
    assert "cycle" not in joblib.load(tmp_path / "models" / "health.joblib")["features"]


def test_rolling_is_causal_and_averages_the_last_k_flights():
    from turboai.features import add_rolling
    df = make_flights()
    r = add_rolling(df, ["s1_mean"], 3)
    g = df[df.unit == 2].sort_values("cycle")["s1_mean"].to_numpy()
    out = r[r.unit == 2]["s1_mean"].to_numpy()
    assert out[0] == g[0] and abs(out[5] - g[3:6].mean()) < 1e-12
    changed = df.copy()
    changed.loc[(changed.unit == 2) & (changed.cycle > 10), "s1_mean"] += 1000
    c = add_rolling(changed, ["s1_mean"], 3)
    early = (c.unit == 2) & (c.cycle <= 10)
    assert (c[early]["s1_mean"].to_numpy() == r[early]["s1_mean"].to_numpy()).all()
    k1 = add_rolling(df, ["s1_mean"], 1)["s1_mean"].to_numpy()
    assert (k1 == df.sort_values(["unit", "cycle"])["s1_mean"].to_numpy()).all()


def test_temporal_trends_use_only_the_current_and_previous_flights():
    import pandas as pd

    from turboai.features import add_temporal_trends

    df = make_flights()
    df["s1_mean"] = df["cycle"] * 2.0
    trend = add_temporal_trends(df, ["s1_mean"], window=5)
    assert trend.groupby("unit").head(1)["trend_s1_mean"].eq(0).all()
    assert trend.groupby("unit").nth(1)["trend_s1_mean"].eq(2).all()
    assert trend.loc[trend["cycle"] > 1, "trend_s1_mean"].eq(2).all()

    changed = df.copy()
    changed.loc[(changed.unit == 2) & (changed.cycle > 10), "s1_mean"] += 1000
    other = add_temporal_trends(changed, ["s1_mean"], window=5)
    early = (trend.unit == 2) & (trend.cycle <= 10)
    pd.testing.assert_series_equal(trend.loc[early, "trend_s1_mean"], other.loc[early, "trend_s1_mean"])


def test_condition_residuals_fit_only_the_first_reference_flights():
    from turboai.features import add_condition_residuals

    df = make_flights()
    df["alt_mean"] = df["cycle"].astype(float)
    df["Mach_mean"] = (df["cycle"] % 3).astype(float)
    df["T24_mean"] = 2 * df["alt_mean"] - 3 * df["Mach_mean"]
    changed = df.copy()
    changed.loc[(changed.unit == 2) & (changed.cycle > 10), "T24_mean"] += 1000

    original = add_condition_residuals(df, ["T24_mean"], ["alt_mean", "Mach_mean"], n_ref=10)
    altered = add_condition_residuals(changed, ["T24_mean"], ["alt_mean", "Mach_mean"], n_ref=10)
    first = (original.unit == 2) & (original.cycle <= 10)
    assert (original.loc[first, "T24_mean"].to_numpy() == altered.loc[first, "T24_mean"].to_numpy()).all()


def test_cycle_is_added_only_for_the_requested_tasks(tmp_path, monkeypatch, demo_dir, capsys):
    from turboai import train
    monkeypatch.setattr(train, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr("sys.argv", ["train", "--flights", str(demo_dir / "flights.parquet"), "--tasks", "health",
                                     "rul", "--models", "baseline", "linear", "--rolling", "3", "--cycle-for", "rul"])
    train.main()
    out = capsys.readouterr().out
    assert "moyenne mobile=3" in out and "pour : rul" in out and "raccourci" not in out
    monkeypatch.setattr("sys.argv", ["train", "--flights", str(demo_dir / "flights.parquet"), "--tasks", "health",
                                     "--models", "baseline", "--cycle-for", "health"])
    train.main()
    assert "raccourci" in capsys.readouterr().out


def test_ridge_is_available_for_rul_only():
    from turboai.models import available, make_model
    assert "ridge" in available("rul") and "ridge" not in available("health")
    assert make_model("rul", "ridge") is not None


def test_svm_is_available_for_classification():
    from turboai.models import available, make_model
    assert "svm" in available("type") and "svm" not in available("health")
    df = make_flights()
    features = feature_columns(df)
    degraded = df[df.is_degraded == 1]
    kind = make_model("type", "svm").fit(degraded[features], degraded["mode"])
    assert set(kind.predict(degraded[features])) <= {"HPT", "HPT+LPT"}


def test_final_is_refused_with_rolling(tmp_path, monkeypatch, demo_dir):
    import pytest

    from turboai import train
    monkeypatch.setattr(train, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr("sys.argv", ["train", "--flights", str(demo_dir / "flights.parquet"), "--rolling", "3", "--final"])
    with pytest.raises(SystemExit):
        train.main()


def test_final_on_one_task_keeps_the_other_metrics_and_exploration_keeps_cv_files(tmp_path, monkeypatch, demo_dir):
    import json

    from turboai import train
    models = tmp_path / "models"
    monkeypatch.setattr(train, "MODELS_DIR", models)
    flights = str(demo_dir / "flights.parquet")

    def run(*extra):
        monkeypatch.setattr("sys.argv", ["train", "--flights", flights, "--models", "baseline", "logreg", "linear", *extra])
        train.main()

    run("--tasks", "health")  # exploration : aucun fichier écrit
    assert not list(models.glob("cv_*.csv")) and not (models / "metrics.json").exists()
    run("--tasks", "health", "rul", "--final")
    run("--tasks", "health", "--final")  # relance d'une seule tâche
    assert set(json.loads((models / "metrics.json").read_text())) == {"health", "rul"}


def test_type_features_drop_flight_conditions_but_other_tasks_keep_them():
    import pandas as pd
    df = pd.DataFrame({"unit": [1], "cycle": [1], "is_degraded": [0], "mode": ["sain"],
                       "alt_mean": [0.0], "Mach_slope": [0.0], "T2_max": [0.0], "TRA_std": [0.0],
                       "T24_mean": [0.0], "T50_slope": [0.0]})
    sensors = ["T24_mean", "T50_slope"]
    assert feature_columns(df, task="type") == sensors
    assert feature_columns(df, task="health") == feature_columns(df) and len(feature_columns(df)) == 6
    assert len(feature_columns(df, task="type", keep_conditions=True)) == 6
    assert feature_columns(df, with_cycle=True, task="type") == sensors + ["cycle"]


def test_type_final_with_relative_stores_the_reference_and_the_sensor_features(tmp_path, monkeypatch, demo_dir, capsys):
    import joblib

    from turboai import train
    monkeypatch.setattr(train, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr("sys.argv", ["train", "--flights", str(demo_dir / "flights.parquet"), "--tasks", "type",
                                     "--models", "baseline", "logreg", "--relative", "10", "--relative-for", "type",
                                     "--final"])
    train.main()
    out = capsys.readouterr().out
    bundle = joblib.load(tmp_path / "models" / "type.joblib")
    assert bundle["relative"] == 10 and "ATTENTION : le type sans" not in out
    assert not any(c.rsplit("_", 1)[0] in train.config.CONDITION_VARS for c in bundle["features"])


def test_type_without_relative_variables_prints_a_warning(tmp_path, monkeypatch, demo_dir, capsys):
    from turboai import train
    monkeypatch.setattr(train, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr("sys.argv", ["train", "--flights", str(demo_dir / "flights.parquet"), "--tasks", "type",
                                     "--models", "baseline", "rf"])
    train.main()
    assert "ATTENTION : le type sans variables relatives" in capsys.readouterr().out
