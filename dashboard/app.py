"""SolarIQ — Monitoraggio e Manutenzione Predittiva Impianto Fotovoltaico (ISBI Traccia C2).

Interfaccia chiara, minimalista e modulare con Progressive Disclosure a 3 livelli,
alimentata esclusivamente dagli artefatti di `ISBI_C2_Notebook_Estivo (1).ipynb`.
"""
import sys
from pathlib import Path
import streamlit as st

APP_DIR = str(Path(__file__).resolve().parent)
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

st.set_page_config(
    page_title="SolarIQ — Monitoraggio Fotovoltaico & Manutenzione Predittiva",
    page_icon=":material/wb_sunny:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from src.data_loader import load_all_core_data
from src.metrics import build_policies
from src.pages import anomalies, data_quality, model_evaluation, overview, predictive_monitoring
from src.ui import inject_global_css, render_top_nav

inject_global_css()
data = load_all_core_data()
policies = build_policies(data["kpi_summary"])

# Single shared threshold state used exclusively by Previsioni & Prestazioni (NEVER global nav!)
if "threshold_policy" not in st.session_state:
    st.session_state["threshold_policy"] = "oof_yj"

PAGES = [
    ("panoramica", "Panoramica"),
    ("anomalie", "Anomalie"),
    ("previsioni", "Previsioni"),
    ("prestazioni", "Prestazioni"),
    ("qualita", "Qualità dei dati"),
]
PAGE_KEYS = [k for k, _ in PAGES]

qp_page = st.query_params.get("page", "")
if "active_page" not in st.session_state:
    st.session_state["active_page"] = qp_page if qp_page in PAGE_KEYS else "panoramica"

active_page = render_top_nav(PAGES, st.session_state["active_page"])
st.session_state["active_page"] = active_page

st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)

if active_page == "panoramica":
    overview.render(data)
elif active_page == "anomalie":
    anomalies.render(data)
elif active_page == "previsioni":
    predictive_monitoring.render(data, policies)
elif active_page == "prestazioni":
    model_evaluation.render(data, policies)
elif active_page == "qualita":
    data_quality.render(data)
