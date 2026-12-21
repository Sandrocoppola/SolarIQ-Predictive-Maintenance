"""Cached data loaders for SolarIQ — reading strictly from definitive Summer notebook artifacts."""
import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TABLES_DIR = DATA_DIR / "tables"


@st.cache_data(show_spinner=False)
def load_kpi_json() -> dict[str, Any]:
    return json.loads((DATA_DIR / "dashboard_kpi_summary.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_intercepts() -> dict[str, float]:
    return json.loads((DATA_DIR / "model_intercepts.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_csv(rel_path: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / rel_path)


@st.cache_data(show_spinner=False)
def load_all_core_data() -> dict[str, Any]:
    """Load all daily and audit datasets exported from `ISBI_C2_Notebook_Estivo (1).ipynb`."""
    return {
        "kpi_json": load_kpi_json(),
        "intercepts": load_intercepts(),
        "kpi_summary": load_csv("dashboard_kpi_summary.csv"),
        "pred_est26": load_csv("dashboard_daily_predictions_Estate26.csv"),
        "oof_est25": load_csv("dashboard_oof_validation_Estate25.csv"),
        "episodes": load_csv("dashboard_episodes_5min.csv"),
        "feat_imp": load_csv("dashboard_feature_importance_14f.csv"),
        "plant_physics": load_csv("dashboard_plant_daily_physics.csv"),
        "inv_daily": load_csv("plant_daily_energy_by_inverter.csv"),
        "cov_daily": load_csv("plant_daily_coverage_and_pyranometers.csv"),
        "ex1_audit": load_csv("data_quality_ex1_energy_audit.csv"),
        "ex1_disc": load_csv("data_quality_ex1_discrepancies.csv"),
        "ex2_gaps": load_csv("data_quality_ex2_gaps.csv"),
        "err_bits": load_csv("data_quality_error1_bits.csv"),
        "err_sim": load_csv("data_quality_error1_simultaneous.csv"),
        "discarded": load_csv("archivio_esperimenti_scartati.csv"),
        # Tables exported directly from the definitive Summer notebook
        "t_causality": load_csv("tables/01_end_to_end_dual_cutoff_causality.csv"),
        "t_peer_qc": load_csv("tables/02_peer_qc_pre_summer_2025.csv"),
        "t_vif": load_csv("tables/03_vif_collinearity_pruning_2025.csv"),
        "t_hist_14v13": load_csv("tables/04_historical_2025_17f_vs_14f_vs_13f.csv"),
        "t_autopsy": load_csv("tables/05_interpolation_incomplete_days_autopsy.csv"),
        "t_distortion": load_csv("tables/06_interpolation_feature_distortion.csv"),
        "t_interp_est": load_csv("tables/07_interpolation_comparison_Estate.csv"),
        "t_primary_tvt": load_csv("tables/09_primary_train_val_test_Estate.csv"),
        "t_folds_est": load_csv("tables/10_primary_wf_folds_Estate25.csv"),
        "t_all9_est": load_csv("tables/11_stress_test_ALL9_Estate.csv"),
        "t_benchmarks": load_csv("tables/13_benchmarks_and_homogeneous_oracles.csv"),
        "t_bootstrap": load_csv("tables/14_bootstrap_7d_Estate26.csv"),
        "t_det_base": load_csv("tables/15_traccia_deterministic_baselines_Est26.csv"),
        "t_geo": load_csv("tables/16_confronto_geometria_2025.csv"),
        "t_geo_prof": load_csv("tables/17_profili_irraggiamento_2025.csv"),
    }


@st.cache_data(show_spinner=False)
def load_intraday_selected() -> pd.DataFrame:
    """Real 5-minute daylight telemetry (05:00–21:30) for anomalous days (2025–2026) and Summer 2026."""
    return pd.read_csv(DATA_DIR / "intraday_5min_selected.csv.gz")
