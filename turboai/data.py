"""Lecture de DS02 (HDF5) par blocs et construction du tableau « une ligne par vol »."""
import argparse
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

from turboai import config
from turboai.features import feature_names, summarize_flight


def _names(f: h5py.File, key: str, default: list[str]) -> list[str]:
    if key not in f:
        return list(default)
    return [v.decode() if isinstance(v, bytes) else str(v) for v in np.array(f[key]).ravel()]


def flight_boundaries(a: np.ndarray) -> pd.DataFrame:
    """a : colonnes (unit, cycle, Fc, hs). Une ligne par vol, avec ses lignes de début et de fin."""
    key = a[:, 0] * 10_000 + a[:, 1]
    change = np.flatnonzero(np.diff(key) != 0) + 1
    start = np.r_[0, change]
    stop = np.r_[change, len(a)]
    out = pd.DataFrame({"unit": a[start, 0].astype(int), "cycle": a[start, 1].astype(int),
                        "Fc": a[start, 2].astype(int), "start": start, "stop": stop})
    if out.duplicated(["unit", "cycle"]).any():
        raise ValueError("Les vols ne sont pas contigus dans le fichier : lecture par blocs impossible.")
    return out


def build_flight_table(path: Path, split: str, batch: int = 100) -> pd.DataFrame:
    """Un tableau par split ('dev' ou 'test') : unit, cycle, Fc, hs, rul, n_samples + 5 statistiques par variable."""
    rows = []
    with h5py.File(path, "r") as f:
        w_names = _names(f, "W_var", config.DEFAULT_W)
        xs_names = _names(f, "X_s_var", config.DEFAULT_XS)
        a_all = np.array(f[f"A_{split}"], dtype=float)
        flights = flight_boundaries(a_all)
        for i in range(0, len(flights), batch):
            part = flights.iloc[i:i + batch]
            lo, hi = int(part.start.iloc[0]), int(part.stop.iloc[-1])
            x = np.hstack([np.array(f[f"W_{split}"][lo:hi], dtype=float),
                           np.array(f[f"X_s_{split}"][lo:hi], dtype=float)])
            y = np.array(f[f"Y_{split}"][lo:hi], dtype=float).ravel()
            for r in part.itertuples():
                s, e = r.start - lo, r.stop - lo
                hs_vals = a_all[r.start:r.stop, 3]
                rows.append([r.unit, r.cycle, r.Fc, hs_vals[0], hs_vals.min() != hs_vals.max(),
                             y[e - 1], e - s, *summarize_flight(x[s:e])])
    cols = ["unit", "cycle", "Fc", "hs", "hs_variable", "rul", "n_samples"]
    df = pd.DataFrame(rows, columns=cols + feature_names(w_names + xs_names))
    df["hs"] = df["hs"].astype(int)
    df.insert(0, "split", split)
    return df


def add_targets(df: pd.DataFrame) -> pd.DataFrame:
    """Cibles : is_degraded (0/1), mode (sain, HPT, HPT+LPT). Le type vient du sous-jeu (colonne « dataset ») s'il en fixe un,
    sinon de MODE_BY_UNIT."""
    df = df.copy()
    df["is_degraded"] = (df["hs"] != config.HEALTHY_VALUE).astype(int)
    by_unit = df["unit"].map(config.MODE_BY_UNIT)
    if "dataset" in df.columns:
        fixed = df["dataset"].map(lambda d: config.DATASETS.get(d, {}).get("mode"))
        by_unit = fixed.where(fixed.notna(), by_unit)
    df["mode"] = by_unit.where(df["is_degraded"] == 1, "sain")
    return df


def find_h5(name: str, data_dir: Path = config.DATA_DIR) -> Path | None:
    """Fichier HDF5 d'un sous-jeu : dans data/, sinon à la racine du projet."""
    for folder in (data_dir, config.ROOT):
        if (folder / config.DATASETS[name]["file"]).exists():
            return folder / config.DATASETS[name]["file"]
    return None


def build_dataset_table(name: str, path: Path, batch: int = 100) -> pd.DataFrame:
    """Tableau « une ligne par vol » d'un sous-jeu (dev + test), moteurs renumérotés, colonne « dataset » ajoutée."""
    parts = []
    for split in ("dev", "test"):
        t = build_flight_table(path, split, batch)
        t["unit"] += config.DATASETS[name]["offset"]
        t.insert(1, "dataset", name)
        parts.append(t)
    return pd.concat(parts, ignore_index=True)


def assign_roles(df: pd.DataFrame, ds02_test_final: bool = False) -> pd.DataFrame:
    """Colonne « role » : « dev » (apprentissage et validation) ou « test » (mesure finale, une seule fois).
    Reprend le découpage de chaque sous-jeu. Les moteurs de test de DS02 (11, 14, 15) ont déjà servi à un test final :
    dès qu'un autre sous-jeu est présent, ils passent en « dev » et le test final se fait sur des moteurs jamais regardés."""
    out = df.copy()
    out["role"] = out["split"]
    if (set(out["dataset"]) - {"DS02"}) and not ds02_test_final:
        out.loc[out["dataset"] == "DS02", "role"] = "dev"
    return out


def check_labels(df: pd.DataFrame) -> list[str]:
    """Contrôles de cohérence. Renvoie la liste des problèmes (vide si tout va bien)."""
    problems = []
    if df["hs_variable"].any():
        problems.append("hs change à l'intérieur d'un vol : le résumé par vol est à revoir.")
    healthy, degraded = df[df.is_degraded == 0], df[df.is_degraded == 1]
    if len(healthy) and len(degraded) and healthy["rul"].mean() <= degraded["rul"].mean():
        problems.append("Les vols « sains » ont une RUL moyenne plus faible que les vols dégradés : "
                        "HEALTHY_VALUE dans config.py est probablement inversé.")
    for unit, g in df.sort_values("cycle").groupby("unit"):
        if (g["is_degraded"].diff().fillna(0) < 0).any():
            problems.append(f"Moteur {unit} : retour de « dégradé » à « sain » (inattendu).")
    unknown = sorted(set(df.loc[df["mode"].isna(), "unit"]))
    if unknown:
        problems.append(f"Moteurs absents de MODE_BY_UNIT : {unknown}")
    return problems


def main() -> None:
    p = argparse.ArgumentParser(description="N-CMAPSS (HDF5) -> un tableau, une ligne par vol, sous-jeux fusionnés")
    p.add_argument("--datasets", nargs="+", default=list(config.DATASETS), choices=list(config.DATASETS),
                   help="sous-jeux à fusionner (un fichier absent est ignoré, sauf DS02)")
    p.add_argument("--data-dir", type=Path, default=config.DATA_DIR)
    p.add_argument("--h5", type=Path, default=None, help="chemin du fichier DS02 s'il n'est pas dans --data-dir")
    p.add_argument("--out", type=Path, default=config.FLIGHTS_PATH)
    p.add_argument("--ds02-test-final", action="store_true",
                   help="garde les moteurs de test de DS02 comme test final (déjà utilisés : déconseillé)")
    args = p.parse_args()
    tables = {}
    for name in args.datasets:
        path = args.h5 if (name == "DS02" and args.h5) else find_h5(name, args.data_dir)
        if path is None:
            if name == "DS02":
                raise SystemExit(f"{config.DATASETS[name]['file']} introuvable dans {args.data_dir}")
            print(f"{name} : {config.DATASETS[name]['file']} introuvable, ignoré.")
            continue
        print(f"{name} : lecture de {path} ...")
        tables[name] = build_dataset_table(name, path)
    first = next(iter(tables.values())).columns.tolist()
    for name, t in tables.items():
        if t.columns.tolist() != first:
            raise SystemExit(f"{name} : colonnes différentes des autres sous-jeux (noms de capteurs ?) : fusion impossible.")
    df = assign_roles(add_targets(pd.concat(tables.values(), ignore_index=True)), args.ds02_test_final)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(args.out, index=False) if args.out.suffix == ".parquet" else df.to_csv(args.out, index=False)
    print(f"{len(df)} vols écrits dans {args.out}")
    engines = df.drop_duplicates("unit")
    print("Moteurs par sous-jeu, rôle et type :")
    print(engines.groupby(["dataset", "role"]).size().unstack(fill_value=0))
    print(df[df.is_degraded == 1].drop_duplicates("unit").groupby(["dataset", "mode"]).size().unstack(fill_value=0))
    print("Vols par moteur (min, médiane, max) :", tuple(df.groupby("unit").size().agg(["min", "median", "max"])))
    print("Classes de vol (Fc) par sous-jeu :")
    print(engines.groupby(["dataset", "Fc"]).size().unstack(fill_value=0))
    for name, g in df.groupby("dataset"):
        for msg in check_labels(g):
            print(f"ATTENTION ({name}) :", msg)


if __name__ == "__main__":
    main()
