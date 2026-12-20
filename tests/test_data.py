import h5py
import numpy as np
import pytest

from turboai import config
from turboai.data import add_targets, build_flight_table, check_labels, flight_boundaries
from turboai.features import summarize_flight


def make_h5(path, hs_inverted=False):
    """Faux fichier au format DS02 : 2 moteurs, 4 vols chacun, 10 mesures par vol."""
    rng = np.random.default_rng(0)
    rows = []
    for unit in (2, 16):
        for cycle in range(1, 5):
            hs = 1 if cycle <= 2 else 0
            rul = 4 - cycle
            for _ in range(10):
                rows.append([unit, cycle, 1, 1 - hs if hs_inverted else hs, rul])
    arr = np.array(rows, dtype=float)
    n = len(arr)
    with h5py.File(path, "w") as f:
        f["A_dev"] = arr[:, :4]
        f["Y_dev"] = arr[:, 4:5]
        f["W_dev"] = rng.normal(size=(n, 4))
        f["X_s_dev"] = rng.normal(size=(n, 14)) + arr[:, 4:5]
        f["W_var"] = np.array(config.DEFAULT_W, dtype="S")
        f["X_s_var"] = np.array(config.DEFAULT_XS, dtype="S")


def test_slope_of_a_line():
    x = np.arange(10, dtype=float).reshape(-1, 1) * 2
    out = summarize_flight(x)
    assert out[config.STATS.index("slope")] == pytest.approx(2.0)
    assert out[config.STATS.index("max")] == 18


def test_boundaries_one_row_per_flight(tmp_path):
    make_h5(tmp_path / "x.h5")
    with h5py.File(tmp_path / "x.h5") as f:
        fl = flight_boundaries(np.array(f["A_dev"]))
    assert len(fl) == 8 and (fl.stop - fl.start == 10).all()


def test_table_shape_and_targets(tmp_path):
    make_h5(tmp_path / "x.h5")
    df = add_targets(build_flight_table(tmp_path / "x.h5", "dev", batch=3))
    assert len(df) == 8
    # 8 colonnes d'identité, 18 variables x 5 statistiques, 2 cibles
    assert df.shape[1] == 8 + 18 * len(config.STATS) + 2
    assert set(df["mode"]) == {"sain", "HPT", "HPT+LPT"}
    assert df.loc[df.unit == 2].query("is_degraded == 1")["mode"].eq("HPT").all()
    assert check_labels(df) == []


def test_inverted_health_is_detected(tmp_path):
    make_h5(tmp_path / "x.h5", hs_inverted=True)
    df = add_targets(build_flight_table(tmp_path / "x.h5", "dev"))
    assert any("inversé" in p for p in check_labels(df))


def test_non_contiguous_flights_are_rejected():
    a = np.array([[2, 1, 1, 1], [2, 2, 1, 1], [2, 1, 1, 1]], dtype=float)
    with pytest.raises(ValueError):
        flight_boundaries(a)
