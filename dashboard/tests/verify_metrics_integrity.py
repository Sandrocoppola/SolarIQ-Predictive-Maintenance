"""Automated integrity verification for SolarIQ against `ISBI_C2_Notebook_Estivo (1).ipynb`.

Verifies:
1. Model version identity (standard L2 Logistic Regression, 14 features, NO teacher / Annuale).
2. Zero residual references to obsolete models or files across source, config, README, and data/.
3. Restored Streamlit security defaults (no disabled CORS/XSRF in `.streamlit/config.toml`).
4. Exact numerical correspondence with the definitive Summer notebook metrics, confusion matrices,
   episode metrics, lead times, thresholds, logit decompositions, geometry & interpolation tables.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import FEATURE_INFO
from src.metrics import (
    average_precision,
    brier_score,
    build_policies,
    confusion_counts,
    episode_metrics_for_predictions,
    get_neutral_simulation_presets,
    get_policy_alarm,
    roc_auc,
)

DATA_DIR = ROOT / "data"
checks = 0


def check(cond: bool, msg: str) -> None:
    global checks
    checks += 1
    if not cond:
        raise AssertionError(f"CHECK FAILED: {msg}")


def check_close(a: float, b: float, tol: float, msg: str) -> None:
    check(abs(float(a) - float(b)) <= tol, f"{msg} (got {a:.6f}, expected {b:.6f}, tol={tol})")


def main() -> None:
    # 1. Verify required files exist and ZERO obsolete Annuale files remain
    req_files = [
        "dashboard_kpi_summary.json",
        "dashboard_kpi_summary.csv",
        "dashboard_daily_predictions_Estate26.csv",
        "dashboard_oof_validation_Estate25.csv",
        "dashboard_episodes_5min.csv",
        "dashboard_feature_importance_14f.csv",
        "dashboard_plant_daily_physics.csv",
        "model_intercepts.json",
        "plant_daily_energy_by_inverter.csv",
        "plant_daily_coverage_and_pyranometers.csv",
        "data_quality_ex1_energy_audit.csv",
        "data_quality_ex1_discrepancies.csv",
        "data_quality_ex2_gaps.csv",
        "data_quality_error1_bits.csv",
        "data_quality_error1_simultaneous.csv",
        "archivio_esperimenti_scartati.csv",
        "intraday_5min_selected.csv.gz",
        "tables/01_end_to_end_dual_cutoff_causality.csv",
        "tables/02_peer_qc_pre_summer_2025.csv",
        "tables/03_vif_collinearity_pruning_2025.csv",
        "tables/04_historical_2025_17f_vs_14f_vs_13f.csv",
        "tables/05_interpolation_incomplete_days_autopsy.csv",
        "tables/06_interpolation_feature_distortion.csv",
        "tables/07_interpolation_comparison_Estate.csv",
        "tables/09_primary_train_val_test_Estate.csv",
        "tables/10_primary_wf_folds_Estate25.csv",
        "tables/11_stress_test_ALL9_Estate.csv",
        "tables/13_benchmarks_and_homogeneous_oracles.csv",
        "tables/14_bootstrap_7d_Estate26.csv",
        "tables/15_traccia_deterministic_baselines_Est26.csv",
        "tables/16_confronto_geometria_2025.csv",
        "tables/17_profili_irraggiamento_2025.csv",
    ]
    for rel in req_files:
        check((DATA_DIR / rel).exists(), f"Missing artifact: {rel}")

    all_data_names = [p.name for p in DATA_DIR.rglob("*") if p.is_file()]
    check(not any("Annuale" in n for n in all_data_names), f"Obsolete Annuale artifact found: {all_data_names}")
    check(not (ROOT / "src" / "pages" / "plant_analytics.py").exists(), "Obsolete plant_analytics.py still exists")

    # 2. Verify ZERO obsolete references in code, README, and config
    forbidden = ["SoftLR", "AmbSoft", "soft_target", "teacher", "AP_Protection_causal", "isbi_c2_consegna_v5", "Env_next"]
    scan_paths = (
        list((ROOT / "src").rglob("*.py"))
        + [ROOT / "app.py", ROOT / "README.md", ROOT / ".streamlit" / "config.toml", ROOT / "scripts" / "prepare_dashboard_data.py"]
    )
    for p in scan_paths:
        txt = p.read_text(encoding="utf-8")
        for term in forbidden:
            if p.name == "prepare_dashboard_data.py" and term in ("teacher", "soft_target", "Annuale"):
                # prepare_dashboard_data.py contains assertion guards referencing forbidden terms
                continue
            check(term.lower() not in txt.lower(), f"Forbidden legacy reference '{term}' found in {p.relative_to(ROOT)}")

    # 3. Light theme, offline assets & security settings in .streamlit/config.toml
    toml_txt = (ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    check('base = "light"' in toml_txt, "config.toml must use light theme")
    check("enableCORS = false" not in toml_txt, "enableCORS must not be disabled in config.toml")
    check("enableXsrfProtection = false" not in toml_txt, "enableXsrfProtection must not be disabled in config.toml")
    check((ROOT / "assets" / "hero_solar_plant.webp").exists(), "Missing offline hero WebP asset")
    check((ROOT / "assets" / "industrial_inverter_field.webp").exists(), "Missing offline inverter field WebP asset")

    # 4. Model identity & definitive notebook correspondence
    kpi_json = json.loads((DATA_DIR / "dashboard_kpi_summary.json").read_text(encoding="utf-8"))
    kpi_csv = pd.read_csv(DATA_DIR / "dashboard_kpi_summary.csv")
    pred_est = pd.read_csv(DATA_DIR / "dashboard_daily_predictions_Estate26.csv")
    oof_est = pd.read_csv(DATA_DIR / "dashboard_oof_validation_Estate25.csv")
    episodes = pd.read_csv(DATA_DIR / "dashboard_episodes_5min.csv")
    fi = pd.read_csv(DATA_DIR / "dashboard_feature_importance_14f.csv")
    intercepts = json.loads((DATA_DIR / "model_intercepts.json").read_text(encoding="utf-8"))
    t_hist = pd.read_csv(DATA_DIR / "tables/04_historical_2025_17f_vs_14f_vs_13f.csv")
    t_bench = pd.read_csv(DATA_DIR / "tables/13_benchmarks_and_homogeneous_oracles.csv")
    t_geo = pd.read_csv(DATA_DIR / "tables/16_confronto_geometria_2025.csv")
    t_caus = pd.read_csv(DATA_DIR / "tables/01_end_to_end_dual_cutoff_causality.csv")

    check("Logistica L2" in kpi_json["model_name"] or "Regressione logistica L2" in kpi_json["model_name"], f"Unexpected model_name: {kpi_json['model_name']}")
    check(len(kpi_json["features_Estate_14"]) == 14, "Expected 14 Estate features in KPI JSON")
    check(set(kpi_json["features_Estate_14"]) == set(FEATURE_INFO.keys()), "KPI JSON features must match FEATURE_INFO")
    check(not any("Annuale" in k for k in kpi_json.keys()), f"Obsolete Annuale key in KPI JSON: {list(kpi_json.keys())}")
    check_close(kpi_json["alpha_T_Est25"], 0.4119, 1e-4, "alpha_T_Est25")
    check_close(kpi_json["th_oof_youden_Estate"], 0.5698, 1e-4, "th_oof_youden_Estate")
    check(len(fi) == 14, "Feature importance must have exactly 14 rows")
    check(set(fi["Feature"]) == set(FEATURE_INFO.keys()), "FEATURE_INFO keys must match exact 14 definitive features")

    # 5. Dynamic threshold policies & dataset shapes
    policies = build_policies(kpi_csv)
    check_close(policies["oof_yj"]["threshold"], 0.569754, 1e-4, "Dynamic Youden 2025 threshold")
    check_close(policies["raw50"]["threshold"], 0.50, 1e-6, "Standard 0.50 threshold")

    check(len(pred_est) == 86, f"Expected 86 Estate 2026 test days, got {len(pred_est)}")
    check(int(pred_est["y_true"].sum()) == 18, f"Expected 18 positive Estate 2026 days, got {int(pred_est['y_true'].sum())}")
    check(len(oof_est) == 64, f"Expected 64 Estate 2025 OOF days, got {len(oof_est)}")
    check(int(oof_est["y_true"].sum()) == 35, f"Expected 35 positive OOF days, got {int(oof_est['y_true'].sum())}")

    # 6. Training / Validation / Test correspondence with notebook Estivo
    row_wf = t_hist[(t_hist["Pipeline"] == "PEERS_PRE25") & (t_hist["Variante"] == "14f (M_FINAL_14f)")].iloc[0]
    check_close(row_wf["WF_Score"], 0.8390, 5e-4, "WF Score 2025")

    tr_row = kpi_csv[(kpi_csv["Protocollo"] == "Estate_Primary_PEERS_PRE25") & (kpi_csv["Split"].str.startswith("1. Training")) & (kpi_csv["Modalita"] == "Raw @0.50")].iloc[0]
    check_close(tr_row["AP"], 0.8832, 5e-4, "Training AP")

    val_ap = average_precision(oof_est["y_true"], oof_est["prob_raw"])
    val_auc = roc_auc(oof_est["y_true"], oof_est["prob_raw"])
    check_close(val_ap, 0.8370, 5e-4, "Validation OOF AP")
    check_close(val_auc, 0.8089, 5e-4, "Validation OOF ROC-AUC")

    te_ap = average_precision(pred_est["y_true"], pred_est["prob_raw"])
    te_auc = roc_auc(pred_est["y_true"], pred_est["prob_raw"])
    te_br_raw = brier_score(pred_est["y_true"], pred_est["prob_raw"])
    te_br_platt = brier_score(pred_est["y_true"], pred_est["prob_platt25"])
    check_close(te_ap, 0.7134, 5e-4, "Test AP")
    check_close(te_auc, 0.8824, 5e-4, "Test ROC-AUC")
    check_close(te_br_raw, 0.1446, 5e-4, "Test Brier Raw")
    check_close(te_br_platt, 0.1111, 5e-4, "Test Brier Platt25")

    # 7. Exact confusion matrices & episode metrics for BOTH 2025 policies
    cm_yj = confusion_counts(pred_est["y_true"], get_policy_alarm(pred_est, policies["oof_yj"]))
    check((cm_yj["TP"], cm_yj["FP"], cm_yj["FN"], cm_yj["TN"]) == (15, 8, 3, 60), f"Youden CM mismatch: {cm_yj}")
    check_close(cm_yj["Prec"], 0.6522, 5e-4, "Youden Precision")
    check_close(cm_yj["Rec"], 0.8333, 5e-4, "Youden Recall")
    check_close(cm_yj["F1"], 0.7317, 5e-4, "Youden F1")

    ep_yj = episode_metrics_for_predictions(pred_est, episodes, get_policy_alarm(pred_est, policies["oof_yj"]))
    check((ep_yj["n_episodes_hit"], ep_yj["n_episodes"]) == (40, 43), f"Episode hit count mismatch: {ep_yj}")
    check_close(ep_yj["ep_recall"], 0.9302, 5e-4, "Youden Episode Recall")
    check_close(ep_yj["lead_mean_h"], 12.72, 2e-2, "Youden Mean Lead Time")

    cm_50 = confusion_counts(pred_est["y_true"], get_policy_alarm(pred_est, policies["raw50"]))
    check((cm_50["TP"], cm_50["FP"], cm_50["FN"], cm_50["TN"]) == (15, 14, 3, 54), f"Raw50 CM mismatch: {cm_50}")
    check_close(cm_50["Prec"], 0.5172, 5e-4, "Raw50 Precision")
    check_close(cm_50["Rec"], 0.8333, 5e-4, "Raw50 Recall")
    check_close(cm_50["F1"], 0.6383, 5e-4, "Raw50 F1")

    # 8. Exact logit contribution reconstruction for every single Estate 2026 day
    c_cols = [c for c in pred_est.columns if c.startswith("contrib_")]
    check(len(c_cols) == 14, f"Expected 14 contrib columns, got {len(c_cols)}")
    b0 = float(intercepts["Estate"])
    logit = b0 + pred_est[c_cols].sum(axis=1).to_numpy(float)
    prob_rec = 1.0 / (1.0 + np.exp(-logit))
    max_diff = float(np.max(np.abs(prob_rec - pred_est["prob_raw"].to_numpy(float))))
    check(max_diff < 1e-6, f"Logit reconstruction max abs diff too large: {max_diff}")

    # 9. Neutral simulation presets use ZERO y_true and return 4 valid unique dates
    presets = get_neutral_simulation_presets(pred_est, policies["oof_yj"])
    check(len(presets) == 4, f"Expected 4 neutral presets, got {len(presets)}")
    check(len({p["target_date"] for p in presets}) == 4, "Presets must have unique dates")
    for p in presets:
        for forbidden_lbl in ("TP", "FP", "FN", "TN"):
            check(forbidden_lbl not in p["label"], f"Preset label leaks outcome: {p['label']}")

    # 10. Causality, benchmarks, geometry, and intraday telemetry sanity
    check((t_caus["Esito"] == "PASS").all() and float(t_caus["Max_Abs_Diff"].max()) == 0.0, "Dual-Cutoff check must PASS with 0.0")
    check(len(t_bench) == 8, f"Expected 8 homogeneous benchmark/oracle rows, got {len(t_bench)}")
    check(len(t_geo) == 3, f"Expected 3 geometry rows, got {len(t_geo)}")
    check_close(float(t_geo.set_index("Modello").loc["Tracker nominale", "R2"]), 0.9787, 5e-4, "Tracker R2")
    check(len(episodes) == 540, f"Expected 540 episodes, got {len(episodes)}")

    intra = pd.read_csv(DATA_DIR / "intraday_5min_selected.csv.gz")
    check(intra["day"].nunique() >= 180, f"Expected >=180 days of intraday telemetry, got {intra['day'].nunique()}")

    print(f"ALL {checks} INTEGRITY CHECKS PASSED — SolarIQ 100% aligned with ISBI_C2_Notebook_Estivo (1).ipynb!")


if __name__ == "__main__":
    main()
