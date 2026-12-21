"""Centralized predictive metrics, dynamic 2025 threshold policies, and period filtering helpers."""
import numpy as np
import pandas as pd


def build_policies(kpi_summary: pd.DataFrame) -> dict[str, dict]:
    """Build operational threshold policies dynamically from exported 2025/2026 KPI artifacts.

    Never hardcodes thresholds: reads exact 2025 OOF Youden threshold from `dashboard_kpi_summary.csv`.
    """
    est = kpi_summary[
        (kpi_summary["Protocollo"] == "Estate_Primary_PEERS_PRE25")
        & (kpi_summary["Split"].str.startswith("3. Test"))
    ]
    yj_rows = est[est["Modalita"].str.startswith("Raw @OOF_YJ")]
    if yj_rows.empty:
        raise ValueError("Soglia Youden 2025 non trovata in dashboard_kpi_summary.csv")
    yj_row = yj_rows.iloc[0]
    th_yj = float(yj_row["th"])
    yj_mod = str(yj_row["Modalita"])

    raw50_rows = est[est["Modalita"] == "Raw @0.50"]
    th_50 = float(raw50_rows.iloc[0]["th"]) if not raw50_rows.empty else 0.50

    th_yj_it4 = f"{th_yj:.4f}".replace(".", ",")
    th_yj_it3 = f"{th_yj:.3f}".replace(".", ",")

    return {
        "oof_yj": {
            "id": "oof_yj",
            "name": f"Soglia Youden 2025 ({th_yj_it4})",
            "short": f"Soglia Youden 2025 ({th_yj_it3})",
            "prob_col": "prob_raw",
            "alarm_col": "alarm_oof_yj",
            "threshold": th_yj,
            "kpi_modalita": yj_mod,
            "desc": (
                f"Soglia stimata sulla validazione storica 2025 ({th_yj_it4}): "
                "riduce i falsi allarmi mantenendo invariata la copertura delle anomalie."
            ),
        },
        "raw50": {
            "id": "raw50",
            "name": "Soglia standard (0,5000)",
            "short": "Soglia standard (0,50)",
            "prob_col": "prob_raw",
            "alarm_col": "alarm_raw50",
            "threshold": th_50,
            "kpi_modalita": "Raw @0.50",
            "desc": (
                "Soglia neutra 0,50 sulla probabilità grezza della regressione logistica: "
                "stessa copertura delle anomalie ma maggior numero di falsi allarmi."
            ),
        },
    }


def filter_df_by_period(df: pd.DataFrame, date_col: str, period_key: str) -> pd.DataFrame:
    """Filter any dataframe containing a YYYY-MM-DD (or timestamp) column using a consistent period key."""
    d_str = df[date_col].astype(str).str.slice(0, 10)
    if period_key == "est25":
        mask = (d_str >= "2025-06-01") & (d_str <= "2025-08-31")
    elif period_key == "est26":
        mask = (d_str >= "2026-06-01") & (d_str <= "2026-08-31")
    elif period_key == "y2025":
        mask = d_str.str.startswith("2025-")
    elif period_key == "y2026":
        mask = d_str.str.startswith("2026-")
    else:
        return df.copy()
    return df.loc[mask].copy()


def average_precision(y_true, y_score, prevalence_std: bool = False) -> float:
    yt = np.asarray(y_true, dtype=float)
    sc = np.asarray(y_score, dtype=float)
    if np.unique(yt).size < 2:
        return float("nan")
    w = np.where(yt == 1.0, 0.5 / yt.mean(), 0.5 / (1.0 - yt.mean())) if prevalence_std else np.ones_like(yt)
    order = np.argsort(-sc, kind="mergesort")
    ss, ys, ws = sc[order], yt[order], w[order]
    tp_w = np.cumsum(ys * ws)
    tot_w = np.cumsum(ws)
    last_idx = np.r_[np.flatnonzero(ss[:-1] != ss[1:]), len(ss) - 1]
    tp_u = tp_w[last_idx]
    tot_u = tot_w[last_idx]
    rec = tp_u / tp_u[-1]
    prec = tp_u / tot_u
    return float(np.sum(np.diff(np.r_[0.0, rec]) * prec))


def roc_auc(y_true, y_score) -> float:
    yt = np.asarray(y_true, dtype=float)
    sc = np.asarray(y_score, dtype=float)
    n1 = float(np.sum(yt == 1.0))
    n0 = float(np.sum(yt == 0.0))
    if n1 == 0 or n0 == 0:
        return float("nan")
    ranks = pd.Series(sc).rank(method="average").to_numpy(dtype=float)
    return float((np.sum(ranks[yt == 1.0]) - n1 * (n1 + 1.0) / 2.0) / (n1 * n0))


def brier_score(y_true, y_prob) -> float:
    yt = np.asarray(y_true, dtype=float)
    pr = np.asarray(y_prob, dtype=float)
    return float(np.mean((pr - yt) ** 2))


def roc_curve_points(y_true, y_score) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    yt = np.asarray(y_true, dtype=float)
    sc = np.asarray(y_score, dtype=float)
    order = np.argsort(-sc, kind="mergesort")
    ss, ys = sc[order], yt[order]
    distinct = np.r_[np.flatnonzero(ss[:-1] != ss[1:]), len(ss) - 1]
    tps = np.cumsum(ys)[distinct]
    fps = (distinct + 1) - tps
    tps = np.r_[0.0, tps]
    fps = np.r_[0.0, fps]
    ths = np.r_[np.inf, ss[distinct]]
    tpr = tps / max(tps[-1], 1.0)
    fpr = fps / max(fps[-1], 1.0)
    return fpr, tpr, ths


def pr_curve_points(y_true, y_score) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    yt = np.asarray(y_true, dtype=float)
    sc = np.asarray(y_score, dtype=float)
    order = np.argsort(-sc, kind="mergesort")
    ss, ys = sc[order], yt[order]
    distinct = np.r_[np.flatnonzero(ss[:-1] != ss[1:]), len(ss) - 1]
    tps = np.cumsum(ys)[distinct]
    tot = distinct + 1.0
    prec = tps / tot
    rec = tps / max(tps[-1], 1.0)
    return np.r_[1.0, prec], np.r_[0.0, rec], ss[distinct]


def confusion_counts(y_true, alarm) -> dict[str, float | int]:
    yt = np.asarray(y_true, dtype=int)
    al = np.asarray(alarm, dtype=int)
    tp = int(np.sum((yt == 1) & (al == 1)))
    fp = int(np.sum((yt == 0) & (al == 1)))
    fn = int(np.sum((yt == 1) & (al == 0)))
    tn = int(np.sum((yt == 0) & (al == 0)))
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * tp / max(2 * tp + fp + fn, 1)
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "Prec": prec, "Rec": rec, "F1": f1}


def classify_outcome(y_true: int, alarm: int) -> str:
    if y_true == 1 and alarm == 1:
        return "TP"
    if y_true == 0 and alarm == 1:
        return "FP"
    if y_true == 1 and alarm == 0:
        return "FN"
    return "TN"


def get_policy_alarm(df_pred: pd.DataFrame, policy: dict) -> pd.Series:
    if policy.get("alarm_col") and policy["alarm_col"] in df_pred.columns:
        return df_pred[policy["alarm_col"]].astype(int)
    return (df_pred[policy["prob_col"]] >= policy["threshold"]).astype(int)


def episode_metrics_for_predictions(df_pred: pd.DataFrame, episodes_df: pd.DataFrame, alarm_series: pd.Series) -> dict:
    """Compute episode recall, new-2h episode recall, and mean lead time with explicit denominators."""
    al_map = pd.Series(alarm_series.to_numpy(bool), index=df_pred["target_date"].astype(str))
    ep = episodes_df.copy()
    ep["day_str"] = ep["day"].astype(str).str.slice(0, 10)
    sub = ep[ep["day_str"].isin(al_map.index)].copy()
    sub["detected"] = sub["day_str"].map(al_map).astype(bool)
    n_ep = len(sub)
    n_hit = int(sub["detected"].sum())
    sub_new = sub[sub["new_2h"].astype(bool)]
    n_new = len(sub_new)
    n_new_hit = int(sub_new["detected"].sum())
    hits = sub[sub["detected"]]
    lead_h = float(hits["lead_hours_from_2355"].mean()) if len(hits) else float("nan")
    lead_min = float(hits["lead_hours_from_2355"].min()) if len(hits) else float("nan")
    lead_med = float(hits["lead_hours_from_2355"].median()) if len(hits) else float("nan")
    return {
        "n_episodes": n_ep,
        "n_episodes_hit": n_hit,
        "ep_recall": n_hit / n_ep if n_ep else float("nan"),
        "n_new2h": n_new,
        "n_new2h_hit": n_new_hit,
        "new2h_recall": n_new_hit / n_new if n_new else float("nan"),
        "lead_mean_h": lead_h,
        "lead_median_h": lead_med,
        "lead_min_h": lead_min,
    }


def get_neutral_simulation_presets(df_pred: pd.DataFrame, policy: dict) -> list[dict]:
    """Derive 4 spoiler-free demo jump presets strictly from day-t predicted probabilities.

    ZERO access to `y_true`, `outcome`, or `M_peak_next_real`!
    """
    th = float(policy["threshold"])
    d = df_pred[["target_date", "prob_raw"]].dropna().copy()
    d["target_date"] = d["target_date"].astype(str)
    d = d.sort_values("prob_raw", ascending=False).reset_index(drop=True)
    if d.empty:
        return []

    chosen: set[str] = set()
    presets: list[dict] = []

    def _pick(label: str, sub: pd.DataFrame, pick_idx: int = 0) -> None:
        cand = sub[~sub["target_date"].isin(chosen)]
        if cand.empty:
            return
        idx = min(max(pick_idx, 0), len(cand) - 1)
        row = cand.iloc[idx]
        dt = str(row["target_date"])
        chosen.add(dt)
        presets.append({"label": label, "target_date": dt, "prob_raw": float(row["prob_raw"])})

    # 1. Highest estimated risk
    _pick("Rischio più elevato", d, 0)

    # 2. Above-threshold moderate alert (median among above-threshold days)
    above = d[d["prob_raw"] >= th]
    if len(above) > 1:
        _pick("Allarme moderato", above, len(above) // 2)

    # 3. Borderline near threshold (closest to decision boundary)
    d_border = d.assign(dist=(d["prob_raw"] - th).abs()).sort_values("dist")
    _pick("Vicino alla soglia", d_border, 0)

    # 4. Low risk day (20th percentile from bottom)
    below = d[d["prob_raw"] < th].sort_values("prob_raw", ascending=True)
    if len(below) > 0:
        _pick("Rischio basso", below, len(below) // 5)

    return presets
