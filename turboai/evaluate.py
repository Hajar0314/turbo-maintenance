"""Métriques des trois modèles."""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score


def nasa_score(y_true, y_pred) -> float:
    """Score NASA : une RUL trop optimiste (prédite > réelle) coûte plus cher qu'une RUL trop prudente."""
    d = np.asarray(y_pred, dtype=float) - np.asarray(y_true, dtype=float)
    return float(np.sum(np.where(d < 0, np.exp(-d / 13) - 1, np.exp(d / 10) - 1)))


def rmse(y_true, y_pred) -> float:
    d = np.asarray(y_pred, dtype=float) - np.asarray(y_true, dtype=float)
    return float(np.sqrt(np.mean(d ** 2)))


def specificity(y, pred) -> float:
    """Part des vols sains qui ne sont PAS signalés."""
    return float(recall_score(1 - np.asarray(y), 1 - np.asarray(pred).astype(int), zero_division=0))


def choose_threshold(y, proba, min_recall: float = 0.85) -> float:
    """Seuil qui maximise la spécificité sous la contrainte rappel >= min_recall.
    (Avec une majorité de vols dégradés, « tout signaler » aurait un rappel de 1 : la précision seule ne suffit pas.)"""
    y, proba = np.asarray(y), np.asarray(proba)
    best_t, best_s = float(proba.min()), -1.0
    for t in np.unique(proba):
        pred = proba >= t
        if recall_score(y, pred, zero_division=0) >= min_recall:
            sp = specificity(y, pred)
            if sp >= best_s:
                best_t, best_s = float(t), sp
    return best_t


def locked_alarm(proba, threshold: float, k: int = 1) -> np.ndarray:
    """Alarme d'UN moteur, vols dans l'ordre. k = 1 : un vol au-dessus du seuil suffit.
    k >= 2 : il faut k vols consécutifs au-dessus du seuil ; l'alarme reste ensuite levée (la dégradation est persistante).
    N'utilise que le passé : valable en service. Un pic isolé ne déclenche plus rien."""
    above = np.asarray(proba, dtype=float) >= threshold
    if k <= 1:
        return above
    run = np.zeros(len(above), dtype=int)
    count = 0
    for i, a in enumerate(above):
        count = count + 1 if a else 0
        run[i] = count
    return np.maximum.accumulate(run >= k)


def persistent_alarm(df: pd.DataFrame, threshold: float, k: int = 1) -> np.ndarray:
    """Alarme de chaque ligne de df (colonnes unit, cycle, pred = probabilité), moteur par moteur, dans l'ordre des vols."""
    d = df[["unit", "cycle", "pred"]].reset_index(drop=True)
    out = np.zeros(len(d), dtype=bool)
    for _, g in d.sort_values("cycle").groupby("unit"):
        out[g.index.to_numpy()] = locked_alarm(g["pred"].to_numpy(), threshold, k)
    return out


def choose_threshold_robust(df: pd.DataFrame, k: int = 1, min_recall: float = 0.85, worst_engine: bool = True,
                            max_candidates: int = 500) -> float:
    """Seuil (avec la règle de persistance k) qui, sous la contrainte rappel >= min_recall, maximise la spécificité du PIRE moteur
    (puis la spécificité groupée). Un seuil réglé sur la moyenne de tous les vols peut noyer un moteur sous les fausses
    alertes (moteur 14 : 31 fausses alertes sur 35 vols sains). df : colonnes unit, cycle, is_degraded, pred."""
    d = df[["unit", "cycle", "is_degraded", "pred"]].sort_values(["unit", "cycle"]).reset_index(drop=True)
    engines = [(g["is_degraded"].to_numpy(), g["pred"].to_numpy()) for _, g in d.groupby("unit")]
    n_pos = int(d["is_degraded"].sum())
    cands = np.unique(d["pred"].to_numpy())
    if len(cands) > max_candidates:
        cands = np.unique(np.quantile(cands, np.linspace(0, 1, max_candidates)))
    best_t, best_key = float(cands.min()), None
    for t in cands:  # croissant : à égalité on garde le seuil le plus haut, comme choose_threshold
        alarms = [locked_alarm(p, t, k) for _, p in engines]
        hits = sum(int((a & (y == 1)).sum()) for a, (y, _) in zip(alarms, engines, strict=True))
        if n_pos and hits / n_pos < min_recall:
            continue
        specs = [1 - a[y == 0].mean() for a, (y, _) in zip(alarms, engines, strict=True) if (y == 0).any()]
        neg = sum(int((y == 0).sum()) for y, _ in engines)
        fa = sum(int((a & (y == 0)).sum()) for a, (y, _) in zip(alarms, engines, strict=True))
        pooled = 1 - fa / neg if neg else 1.0
        key = ((min(specs) if specs else 1.0) if worst_engine else pooled, pooled)
        if best_key is None or key >= best_key:
            best_t, best_key = float(t), key
    return best_t


def health_per_engine(df: pd.DataFrame, threshold: float, k: int = 1) -> pd.DataFrame:
    """Rappel et spécificité de chaque moteur au seuil choisi : un seuil moyen peut cacher un moteur très mal servi."""
    d = df.reset_index(drop=True).assign(alarm=persistent_alarm(df, threshold, k))
    rows = []
    for unit, g in d.groupby("unit"):
        pos, neg = g[g["is_degraded"] == 1], g[g["is_degraded"] == 0]
        rows.append({"moteur": unit, "vols_sains": len(neg), "vols_degrades": len(pos),
                     "rappel": float(pos["alarm"].mean()) if len(pos) else np.nan,
                     "specificite": float(1 - neg["alarm"].mean()) if len(neg) else np.nan,
                     "fausses_alertes": int(neg["alarm"].sum())})
    return pd.DataFrame(rows).set_index("moteur")


def health_metrics(y, proba, threshold: float, pred=None) -> dict:
    """pred : alarmes déjà décidées (règle de persistance) ; sinon proba >= threshold. Les AUC viennent toujours de proba."""
    pred = (np.asarray(proba) >= threshold) if pred is None else np.asarray(pred, dtype=bool)
    try:
        auc = float(roc_auc_score(y, proba))
    except ValueError:
        auc = float("nan")
    rec, spe = float(recall_score(y, pred, zero_division=0)), specificity(y, pred)
    return {"roc_auc": auc, "pr_auc": float(average_precision_score(y, proba)),
            "recall": rec, "specificity": spe, "balanced_accuracy": (rec + spe) / 2,
            "precision": float(precision_score(y, pred, zero_division=0)),
            "f1": float(f1_score(y, pred, zero_division=0)), "threshold": float(threshold)}


def type_metrics(y, pred) -> dict:
    return {"f1_macro": float(f1_score(y, pred, average="macro", zero_division=0))}


def rul_metrics(y, pred, degraded) -> dict:
    y, pred, degraded = np.asarray(y), np.asarray(pred), np.asarray(degraded).astype(bool)
    return {"rmse": rmse(y, pred),
            "rmse_degraded": rmse(y[degraded], pred[degraded]) if degraded.any() else float("nan"),
            "nasa_score": nasa_score(y, pred)}
