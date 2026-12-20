"""Données de démonstration partagées par les tests."""
import numpy as np
import pandas as pd

from turboai import config


def make_flights(seed=0):
    """Données de démonstration : 9 moteurs, 30 à 70 vols, un signal qui augmente avec l'usure."""
    rng = np.random.default_rng(seed)
    rows = []
    for i, unit in enumerate(config.DEV_UNITS + config.TEST_UNITS):
        life = 30 + 5 * i  # durées de vie différentes : la baseline ne peut pas être parfaite
        for c in range(1, life + 1):
            wear = c / life
            degraded = int(c > life / 2)
            rows.append({"split": "dev" if unit in config.DEV_UNITS else "test", "unit": unit, "cycle": c,
                         "Fc": 1, "hs": 1 - degraded, "hs_variable": False, "rul": life - c, "n_samples": 100,
                         "is_degraded": degraded,
                         "mode": "sain" if not degraded else config.MODE_BY_UNIT[unit],
                         "s1_mean": wear * 5 + rng.normal(0, .3), "s2_mean": rng.normal(),
                         "s3_mean": wear * 2 * (config.MODE_BY_UNIT[unit] == "HPT+LPT") + rng.normal(0, .3)})
    return pd.DataFrame(rows)
