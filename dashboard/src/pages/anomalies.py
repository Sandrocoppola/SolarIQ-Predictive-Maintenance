"""Pagina 2 — Anomalie: progressive disclosure con KPI cliccabili, calendario e ispezione a 5 minuti."""
import pandas as pd
import streamlit as st

from src.charts import (
    PLOTLY_CONFIG,
    fig_anomaly_calendar,
    fig_episodes_duration_hist,
    fig_episodes_hourly,
    fig_episodes_monthly,
    fig_intraday_5min,
    fig_physical_conditions_compare,
    fig_summer_25_vs_26_rates,
)
from src.config import COLORS, PERIOD_FULL_LABELS, PERIOD_OPTIONS
from src.data_loader import load_intraday_selected
from src.metrics import filter_df_by_period
from src.ui import kpi_card_content, page_header, pill_html, section_title, soft_note


@st.dialog("Dettaglio episodi, durate e definizioni", width="large")
def _dialog_episodes(ep_f: pd.DataFrame, n_slots: int, period_label: str) -> None:
    n_ep = len(ep_f)
    n_new2h = int(ep_f["new_2h"].astype(bool).sum()) if n_ep else 0
    med_m = float(ep_f["minutes"].median()) if n_ep else 0.0
    p90_m = float(ep_f["minutes"].quantile(0.90)) if n_ep else 0.0
    max_m = int(ep_f["minutes"].max()) if n_ep else 0

    st.caption(f"Periodo selezionato: {period_label}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Episodi consecutivi", f"{n_ep}")
    c2.metric("Record a 5 minuti", f"{n_slots}")
    c3.metric("Nuove insorgenze (≥2h)", f"{n_new2h}")
    c4.metric("Mediana / P90 / Max", f"{med_m:.0f} / {p90_m:.0f} / {max_m} min" if n_ep else "N/D")

    st.markdown(
        """
- **Record anomali (5 min):** singoli intervalli in cui `ERROR1 & 128` è attivo su Inverter5.
- **Episodi consecutivi:** sequenze contigue di record anomali.
- **Giornata anomala:** giorno con almeno un record `ERROR1 & 128`.
- **Nuova insorgenza (`≥2h`):** episodio preceduto da almeno 2 ore consecutive senza anomalia.
        """
    )

    tab_d, tab_h = st.tabs(["Distribuzione delle durate", "Fascia oraria di inizio"])
    with tab_d:
        st.plotly_chart(fig_episodes_duration_hist(ep_f, height=270), width="stretch", config=PLOTLY_CONFIG)
    with tab_h:
        st.plotly_chart(fig_episodes_hourly(ep_f, height=270), width="stretch", config=PLOTLY_CONFIG)


@st.dialog("Giornate anomale · Confronto Estate 2025 vs Estate 2026", width="large")
def _dialog_summers(cov_all: pd.DataFrame) -> None:
    st.caption("Confronto storico fisso sulle sole giornate complete (indipendente dal filtro periodo).")
    st.plotly_chart(fig_summer_25_vs_26_rates(cov_all, height=285), width="stretch", config=PLOTLY_CONFIG)
    soft_note(
        "blue",
        "Differenza strutturale tra i due anni",
        "Tra Estate 2025 ed Estate 2026 cambiano sia la frequenza complessiva delle giornate anomale (54,1% → 20,9%) "
        "sia la probabilità di ripetizione al giorno successivo (72,7% → 25,0%). Questo spiega perché una semplice regola di persistenza perde efficacia nel 2026.",
    )


@st.dialog("Condizioni fisiche: giornate normali vs anomale", width="large")
def _dialog_physics(merged_f: pd.DataFrame, alpha_t: float, period_label: str) -> None:
    st.caption(f"Periodo selezionato: {period_label} · Solo giornate con copertura 100%.")
    st.plotly_chart(fig_physical_conditions_compare(merged_f, height=410), width="stretch", config=PLOTLY_CONFIG)
    soft_note(
        "neutral",
        "Indice elettrotermico empirico e cautela interpretativa",
        f"L'indice empirico è definito come M(t) = I_dem(t) + α·(T_peer(t) − 60) con α = {alpha_t:.4f} A/°C (stimato su Estate 2025), "
        "dove I_dem è stimata dagli inverter di riferimento e M_peak è il massimo istantaneo giornaliero. "
        "Le differenze osservate indicano condizioni associate a una maggiore frequenza degli eventi e non dimostrano da sole la causa fisica.",
    )


def render(data: dict) -> None:
    cov_all = data["cov_daily"]
    ep_all = data["episodes"].copy()
    ep_all["day_str"] = ep_all["day"].astype(str).str.slice(0, 10)
    phys_all = data["plant_physics"]
    alpha_t = float(data["kpi_json"].get("alpha_T_Est25", 0.4119))

    page_header(
        "Analisi anomalie",
        "Frequenza, calendario e condizioni operative degli eventi termici ERROR1 & 128 su Inverter5.",
    )

    # Compact Period Filter
    period_labels = dict(PERIOD_OPTIONS)
    if "an_period" not in st.session_state:
        st.session_state["an_period"] = "all"

    c_p, c_sp = st.columns([3.0, 2.0], vertical_alignment="center")
    with c_p:
        period_key = st.segmented_control(
            "Periodo",
            options=[k for k, _ in PERIOD_OPTIONS],
            format_func=lambda k: period_labels[k],
            selection_mode="single",
            label_visibility="collapsed",
            key="an_period",
        )
        if period_key is None:
            period_key = "all"
    with c_sp:
        st.markdown(
            f"<div style='text-align:right;font-size:0.83rem;color:{COLORS['muted']};'>"
            f"Periodo attivo: <strong style='color:{COLORS['text']};'>{PERIOD_FULL_LABELS[period_key]}</strong></div>",
            unsafe_allow_html=True,
        )

    cov_f = filter_df_by_period(cov_all, "date", period_key)
    ep_f = filter_df_by_period(ep_all, "day_str", period_key)
    phys_f = filter_df_by_period(phys_all, "issue_date", period_key)

    eval_mask = ~cov_f["excluded_day"].astype(bool)
    n_eval = int(eval_mask.sum())
    n_anom_days = int((cov_f.loc[eval_mask, "state_today"] == 1.0).sum())
    n_slots = int(cov_f["n_bit128_slots"].sum())
    n_ep = len(ep_f)
    med_dur = float(ep_f["minutes"].median()) if n_ep else 0.0
    freq_pct = (n_anom_days / n_eval * 100.0) if n_eval else 0.0

    # 1. Four Clean Clickable KPI Cards (Progressive Disclosure — Level 1 -> Level 2 dialogs)
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        with st.container(border=True):
            kpi_card_content("Episodi rilevati", f"{n_ep}", foot=f"{n_slots} record a 5 minuti nel periodo", icon="activity", tone="red")
            if st.button("Definizioni e durate ↗", key="an_btn_ep", width="stretch"):
                _dialog_episodes(ep_f, n_slots, PERIOD_FULL_LABELS[period_key])
    with k2:
        with st.container(border=True):
            kpi_card_content("Giornate anomale", f"{n_anom_days}", foot=f"su {n_eval} giornate complete valutabili", icon="calendar", tone="amber")
            if st.button("Estate 2025 vs 2026 ↗", key="an_btn_days", width="stretch"):
                _dialog_summers(cov_all)
    with k3:
        with st.container(border=True):
            kpi_card_content("Durata mediana", f"{med_dur:.0f}" if n_ep else "N/D", unit="min" if n_ep else "", foot="Singolo episodio consecutivo", icon="clock", tone="blue")
            if st.button("Istogramma durate ↗", key="an_btn_dur", width="stretch"):
                _dialog_episodes(ep_f, n_slots, PERIOD_FULL_LABELS[period_key])
    with k4:
        with st.container(border=True):
            kpi_card_content("Frequenza giornate", f"{freq_pct:.1f}%", foot="Quota giornate con almeno un evento", icon="thermometer", tone="green")
            if st.button("Confronto fisico ↗", key="an_btn_freq", width="stretch"):
                merged_quick = cov_f.merge(
                    phys_f[["issue_date", "M_peak", "sd6_max_ewma3", "I_plat", "I_spike"]],
                    left_on="date", right_on="issue_date", how="left",
                )
                _dialog_physics(merged_quick, alpha_t, PERIOD_FULL_LABELS[period_key])

    # 2. Temporal Distribution + Anomaly Calendar
    section_title("Distribuzione temporale e calendario", "Andamento mensile degli episodi e mappa giornaliera delle anomalie.")
    with st.container(border=True):
        st.markdown(f"<div style='font-weight:600;font-size:0.95rem;margin-bottom:0.2rem;'>Episodi mensili ({PERIOD_FULL_LABELS[period_key]})</div>", unsafe_allow_html=True)
        st.plotly_chart(fig_episodes_monthly(ep_f, height=285), width="stretch", config=PLOTLY_CONFIG)

    with st.container(border=True):
        c_ch, c_leg = st.columns([2.4, 2.6], vertical_alignment="center")
        with c_ch:
            st.markdown("<div style='font-weight:600;font-size:0.95rem;'>Calendario giornaliero Inverter5</div>", unsafe_allow_html=True)
        with c_leg:
            st.markdown(
                f"<div style='text-align:right;display:flex;justify-content:flex-end;gap:0.45rem;flex-wrap:wrap;'>"
                f"{pill_html('Normale (100% cov.)', 'green')}{pill_html('Anomalia bit 128', 'red')}{pill_html('Esclusa / Incompleta', 'slate')}</div>",
                unsafe_allow_html=True,
            )
        if period_key in ("est25", "y2025"):
            st.plotly_chart(fig_anomaly_calendar(cov_f, 2025, height=285), width="stretch", config=PLOTLY_CONFIG)
        elif period_key in ("est26", "y2026"):
            st.plotly_chart(fig_anomaly_calendar(cov_f, 2026, height=285), width="stretch", config=PLOTLY_CONFIG)
        else:
            cal1, cal2 = st.columns(2)
            with cal1:
                st.plotly_chart(fig_anomaly_calendar(cov_f, 2025, height=285), width="stretch", config=PLOTLY_CONFIG)
            with cal2:
                st.plotly_chart(fig_anomaly_calendar(cov_f, 2026, height=285), width="stretch", config=PLOTLY_CONFIG)

    # 3. Concise Physical Summary + Button to Detailed Boxplot Dialog
    merged_f = cov_f.merge(
        phys_f[["issue_date", "M_peak", "sd6_max_ewma3", "I_plat", "I_spike"]],
        left_on="date", right_on="issue_date", how="left",
    )
    norm_s = merged_f[merged_f["state_today"] == 0.0]
    anom_s = merged_f[merged_f["state_today"] == 1.0]

    section_title("Condizioni operative associate agli eventi", "Sintesi delle grandezze mediane nelle giornate anomale rispetto alle normali.")
    with st.container(border=True):
        c_m1, c_m2, c_m3, c_btn = st.columns([1.2, 1.2, 1.2, 1.3], vertical_alignment="center")
        if not anom_s.empty and not norm_s.empty:
            c_m1.metric("T_WR1 max mediana", f"{anom_s['t5_max_c'].median():.1f} °C", f"{anom_s['t5_max_c'].median() - norm_s['t5_max_c'].median():+.1f} °C vs normali", delta_color="off")
            c_m2.metric("Potenza max mediana", f"{anom_s['p5_max_kw'].median():.1f} kW", f"{anom_s['p5_max_kw'].median() - norm_s['p5_max_kw'].median():+.1f} kW vs normali", delta_color="off")
            c_m3.metric("Indice M_peak mediano", f"{anom_s['M_peak'].median():.1f} A eq.", f"{anom_s['M_peak'].median() - norm_s['M_peak'].median():+.1f} A vs normali", delta_color="off")
        else:
            c_m1.caption("Servono giornate normali e anomale nel periodo.")
        with c_btn:
            if st.button("Confronto fisico completo ↗", key="an_btn_phys", width="stretch"):
                _dialog_physics(merged_f, alpha_t, PERIOD_FULL_LABELS[period_key])

    # 4. Interactive Real 5-Minute Intraday Day / Episode Explorer
    section_title("Ispezione a 5 minuti di una giornata anomala", "Seleziona una giornata del periodo per osservare potenza, irraggiamento, temperatura e corrente prima, durante e dopo gli eventi.")
    intra_df = load_intraday_selected()
    avail_days = set(intra_df["day"].astype(str).unique())
    anom_days_f = sorted(d for d in ep_f["day_str"].unique() if d in avail_days)

    if not anom_days_f:
        st.info("Nessuna giornata anomala con telemetria a 5 minuti nel periodo selezionato.")
        return

    ep_by_day = ep_f.groupby("day_str").agg(n_ep=("minutes", "count"), max_m=("minutes", "max"), tot_m=("minutes", "sum")).to_dict("index")
    default_day = max(anom_days_f, key=lambda d: (ep_by_day[d]["tot_m"], ep_by_day[d]["n_ep"]))

    with st.container(border=True):
        sel_day = st.selectbox(
            "Giornata anomala",
            anom_days_f,
            index=anom_days_f.index(default_day),
            format_func=lambda d: f"{d} · {ep_by_day[d]['n_ep']} episodi ({int(ep_by_day[d]['tot_m'])} min totali)",
            key="an_inspect_day",
        )
        st.plotly_chart(fig_intraday_5min(intra_df, sel_day, "Telemetria reale", show_anomalies=True, height=375), width="stretch", config=PLOTLY_CONFIG)
        day_eps = ep_f[ep_f["day_str"] == sel_day]
        if not day_eps.empty:
            disp_ep = pd.DataFrame({
                "Inizio": day_eps["start"].astype(str).str.slice(11, 16),
                "Fine": day_eps["end"].astype(str).str.slice(11, 16),
                "Durata (min)": day_eps["minutes"].astype(int),
                "Nuova insorgenza (≥2h)": day_eps["new_2h"].map(lambda b: "Sì" if bool(b) else "No"),
                "Inverter simultanei": day_eps["simultaneous_at_start"].astype(int),
            })
            st.dataframe(disp_ep, width="stretch", hide_index=True)
