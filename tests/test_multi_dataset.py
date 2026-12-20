"""Fusion de plusieurs sous-jeux N-CMAPSS : numéros de moteur uniques, type par sous-jeu, rôles dev / test."""
import h5py
import numpy as np
import pandas as pd
import pytest

from turboai import config
from turboai.data import add_targets, assign_roles, build_dataset_table, check_labels
from turboai.models import make_model
from turboai.train import cross_validate, feature_columns, final_test, save_model


def make_h5(path, units_dev=(2, 5), units_test=(11,), n_cycles=8):
    """Faux fichier au format N-CMAPSS : mêmes numéros de moteur que dans les autres sous-jeux (c'est le piège)."""
    rng = np.random.default_rng(len(str(path)))
    with h5py.File(path, "w") as f:
        for split, units in (("dev", units_dev), ("test", units_test)):
            rows = []
            for unit in units:
                for cycle in range(1, n_cycles + 1):
                    hs = 1 if cycle <= 3 else 0
                    rows += [[unit, cycle, 1, hs, n_cycles - cycle]] * 6
            arr = np.array(rows, dtype=float)
            f[f"A_{split}"] = arr[:, :4]
            f[f"Y_{split}"] = arr[:, 4:5]
            f[f"W_{split}"] = rng.normal(size=(len(arr), 4))
            f[f"X_s_{split}"] = rng.normal(size=(len(arr), 14)) + arr[:, 4:5]
        f["W_var"] = np.array(config.DEFAULT_W, dtype="S")
        f["X_s_var"] = np.array(config.DEFAULT_XS, dtype="S")


@pytest.fixture
def fused(tmp_path):
    tables = []
    for name in ("DS02", "DS01", "DS03"):
        make_h5(tmp_path / f"{name}.h5")
        tables.append(build_dataset_table(name, tmp_path / f"{name}.h5", batch=7))
    return assign_roles(add_targets(pd.concat(tables, ignore_index=True)))


def test_unit_numbers_stay_unique_across_datasets(fused):
    assert fused.groupby("unit")["dataset"].nunique().eq(1).all()
    assert set(fused.loc[fused.dataset == "DS01", "unit"]) == {1002, 1005, 1011}
    assert set(fused.loc[fused.dataset == "DS03", "unit"]) == {3002, 3005, 3011}
    assert set(fused.loc[fused.dataset == "DS02", "unit"]) == {2, 5, 11}


def test_mode_comes_from_the_dataset(fused):
    deg = fused[fused.is_degraded == 1]
    assert deg[deg.dataset == "DS01"]["mode"].eq("HPT").all()
    assert deg[deg.dataset == "DS03"]["mode"].eq("HPT+LPT").all()
    assert deg[(deg.dataset == "DS02") & (deg.unit == 2)]["mode"].eq("HPT").all()  # DS02 : MODE_BY_UNIT
    assert check_labels(fused) == []


def test_ds02_test_engines_become_dev_once_other_datasets_are_present(fused):
    assert set(fused.loc[fused.dataset == "DS02", "role"]) == {"dev"}
    assert set(fused.loc[(fused.dataset != "DS02") & (fused.split == "test"), "role"]) == {"test"}
    assert fused[fused.role == "test"].unit.nunique() == 2


def test_ds02_alone_keeps_its_own_split(fused):
    r = assign_roles(fused[fused.dataset == "DS02"].drop(columns="role"))
    assert set(r.loc[r.unit == 11, "role"]) == {"test"}
    r = assign_roles(fused.drop(columns="role"), ds02_test_final=True)
    assert set(r.loc[r.unit == 11, "role"]) == {"test"}


def test_metadata_columns_are_not_features(fused):
    cols = feature_columns(fused)
    assert not {"dataset", "role", "unit", "Fc"} & set(cols)
    assert len(cols) == 18 * len(config.STATS)


def test_cv_and_final_test_use_the_roles(fused):
    feats = feature_columns(fused)
    dev = fused[config.split_roles(fused)[0]]
    cv = cross_validate(dev, "rul", ["baseline", "linear"], feats)
    assert set(cv["linear"]["unit"]) == set(dev.unit)  # un pli par moteur, tous sous-jeux confondus
    assert set(cv["linear"]["unit"]).isdisjoint(set(fused[fused.role == "test"].unit))
    assert final_test(fused, "rul", "baseline", feats, None)["rmse"] >= 0


def test_models_trained_on_the_fusion_are_saved_and_reloadable(fused, tmp_path):
    feats = feature_columns(fused)
    save_model("rul", "pls", fused, feats, None, {}, models_dir=tmp_path)
    import joblib
    m = joblib.load(tmp_path / "rul.joblib")["model"]
    out = m.predict(fused[feats].head(5))
    assert out.shape == (5,) and (out >= 0).all()


@pytest.mark.parametrize("task,name", [("rul", "pls"), ("health", "logreg_reg"), ("type", "logreg_reg")])
def test_new_candidate_models_exist(task, name):
    assert make_model(task, name) is not None
