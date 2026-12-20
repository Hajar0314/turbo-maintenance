from turboai import config
from turboai.report import build_report


def test_report_has_one_row_per_test_engine_and_a_baseline(demo_dir):
    r = build_report(demo_dir / "models", demo_dir / "flights.parquet")
    assert list(r["sante"]["moteur"]) == sorted(config.TEST_UNITS)
    assert list(r["rul"]["moteur"].astype(str)) == [str(u) for u in sorted(config.TEST_UNITS)] + ["tous"]
    assert {"rmse_modele", "rmse_baseline", "biais_modele"} <= set(r["rul"].columns)
    assert r["sante"]["rappel"].between(0, 1).all() and r["sante"]["specificite"].between(0, 1).all()
    assert (r["sante"]["fausses_alertes"] >= r["sante"]["dont_5_vols_avant_le_debut"]).all()
    assert r["posthoc"]["recall"] >= 0.85 and r["type"]["part_bien_classes"].between(0, 1).all()
