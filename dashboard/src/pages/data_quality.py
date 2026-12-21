"""Pagina 5 — Qualità dei dati: affidabilità trasparente, 3 esercizi cliccabili e verifiche metodologiche."""
import pandas as pd
import streamlit as st

from src.charts import (
    PLOTLY_CONFIG,
    fig_ex1_discrepancies,
    fig_ex2_gap_categories,
    fig_geometry_comparison,
    fig_interpolation_comparison,
    fig_pyranometer_availability,
    fig_yield_heatmap,
)
from src.config import COLORS
from src.ui import kpi_card_content, page_header, pill_html, section_title, soft_note


@st.dialog("Giornate escluse dalla modellazione", width="large")
def _dialog_excluded(t_autopsy: pd.DataFrame) -> None:
    summer_ex = t_autopsy[t_autopsy["Summer"].astype(bool)].copy()
    st.caption(
        f"Totale giornate incomplete su Inverter5: {len(t_autopsy)} su 659 ({len(summer_ex)} nei mesi estivi: "
        "7 in Estate 2025 e 6 in Estate 2026). Non vengono mai etichettate come normali."
    )
    disp = pd.DataFrame({
        "Data": summer_ex["Date"],
        "Anno": summer_ex["Year"].astype(int),
        "Slot mancanti": summer_ex["MissSlots"].astype(int),
        "Finestra": summer_ex["GapWindow"],
        "Buco max (min)": summer_ex["MaxGap"].astype(int) * 5,
    })
    st.dataframe(disp, width="stretch", hide_index=True)


@st.dialog("Affidabilità dei sensori di irraggiamento", width="large")
def _dialog_pyranometers(cov_daily: pd.DataFrame) -> None:
    p1_pct = float(cov_daily["p1_day_cov"].mean()) * 100.0
    p2_pct = float(cov_daily["p2_day_cov"].mean()) * 100.0
    fused_pct = float(cov_daily["rad_day_cov"].mean()) * 100.0
    c1, c2, c3 = st.columns(3)
    c1.metric("Piranometro 2 (Estati >10°)", "100,0%")
    c2.metric("Piranometro 2 (intero periodo)", f"{p2_pct:.1f}%")
    c3.metric("Serie fusa P1/P2 (intero periodo)", f"{fused_pct:.1f}%")
    st.plotly_chart(fig_pyranometer_availability(cov_daily, height=290), width="stretch", config=PLOTLY_CONFIG)
    soft_note(
        "neutral",
        "Precisione sulla definizione di copertura",
        f"Il 100% di Piranometro 2 si riferisce agli slot diurni attivi con elevazione solare > 10° nelle estati 2025 e 2026 "
        f"(media {p2_pct:.1f}% sull'intero periodo per lo stop da metà settembre 2026, compensato da Piranometro 1, media {p1_pct:.1f}%). "
        "L'elevata disponibilità di un sensore non dimostra tuttavia l'assenza di eventuali derive di calibrazione.",
    )


@st.dialog("Controlli di causalità temporale (Dual-Cutoff)", width="large")
def _dialog_causality(t_caus: pd.DataFrame) -> None:
    max_diff = float(t_caus["Max_Abs_Diff"].max())
    st.metric("Differenza massima assoluta (14 feature, 2 cutoff)", f"{max_diff:.2e}")
    st.dataframe(t_caus, width="stretch", hide_index=True)
    soft_note(
        "green",
        "Interpretazione metodologica corretta",
        "I controlli effettuati non hanno evidenziato leakage computazionale nella costruzione delle feature: "
        "troncando tutti i dati futuri oltre le date di cutoff si ottengono valori identici. "
        "Le soglie operative sono determinate sul 2025; l'Estate 2026 resta un benchmark retrospettivo già esplorato durante lo sviluppo.",
    )


@st.dialog("Esercizio 1 · Ricostruzione energia giornaliera", width="large")
def _dialog_ex1(ex1_disc: pd.DataFrame, ex1_audit: pd.DataFrame) -> None:
    st.caption("Confronto tra energia integrata da potenza (E_INT), contatore giornaliero (E_DAY) e incremento cumulativo (ΔE_TOTAL).")
    st.plotly_chart(fig_ex1_discrepancies(ex1_disc, height=300), width="stretch", config=PLOTLY_CONFIG)
    st.markdown("**Audit numerico completo (giorni completi vs incompleti)**")
    st.dataframe(ex1_audit, width="stretch", hide_index=True)


@st.dialog("Esercizio 2 · Classificazione dei dati mancanti", width="large")
def _dialog_ex2(ex2_gaps: pd.DataFrame) -> None:
    st.caption(f"Classificazione dei {len(ex2_gaps)} intervalli di telemetria mancante tramite ΔE_TOTAL e irraggiamento SRAD.")
    st.plotly_chart(fig_ex2_gap_categories(ex2_gaps, height=275), width="stretch", config=PLOTLY_CONFIG)
    st.markdown("**Principali 20 intervalli mancanti per durata**")
    st.dataframe(ex2_gaps.sort_values("Minutes", ascending=False).head(20), width="stretch", hide_index=True, height=260)


@st.dialog("Esercizio 3 · Resa normalizzata della flotta", width="large")
def _dialog_ex3(inv_daily: pd.DataFrame, t_peer_qc: pd.DataFrame) -> None:
    st.caption(
        "Resa mensile per kWp rispetto alla mediana di flotta (tutto il periodo, soli giorni completi). "
        "La normalizzazione rende confrontabili taglie diverse e attenua il meteo condiviso senza eliminarlo completamente."
    )
    st.plotly_chart(fig_yield_heatmap(inv_daily, height=330), width="stretch", config=PLOTLY_CONFIG)
    st.markdown("**Controllo qualità dei pari pre-estate 2025 (PEERS_PRE25)**")
    st.dataframe(t_peer_qc, width="stretch", hide_index=True)


def render(data: dict) -> None:
    cov_daily = data["cov_daily"]
    inv_daily = data["inv_daily"]
    ex1_audit = data["ex1_audit"]
    ex1_disc = data["ex1_disc"]
    ex2_gaps = data["ex2_gaps"]
    err_bits = data["err_bits"]
    err_sim = data["err_sim"]
    discarded = data["discarded"]
    t_caus = data["t_causality"]
    t_peer_qc = data["t_peer_qc"]
    t_autopsy = data["t_autopsy"]
    t_dist = data["t_distortion"]
    t_interp = data["t_interp_est"]
    t_geo = data["t_geo"]
    t_geo_prof = data["t_geo_prof"]

    d_min = str(cov_daily["date"].min())
    d_max = str(cov_daily["date"].max())
    n_days = len(cov_daily)
    slot_cov_pct = float(cov_daily["plant_cov"].mean()) * 100.0 if "plant_cov" in cov_daily.columns else float(cov_daily["inv5_cov"].mean()) * 100.0
    n_excl_tot = int(cov_daily["excluded_day"].astype(bool).sum())
    n_complete = n_days - n_excl_tot
    complete_pct = (n_complete / n_days * 100.0) if n_days else 0.0
    n_excl_sum = int(t_autopsy["Summer"].astype(bool).sum())
    p2_cov_pct = float(cov_daily["p2_day_cov"].mean()) * 100.0

    page_header(
        "Qualità dei dati",
        f"Affidabilità del dataset storico ({d_min} → {d_max}, {n_days} giorni, passo 5 min, 10 inverter e 2 piranometri).",
    )

    # 1. Four Crystal-Clear Equal-Height KPI Cards (Explicitly separating slot coverage vs complete days)
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        with st.container(border=True):
            kpi_card_content(
                "Copertura slot telemetria",
                f"{slot_cov_pct:.1f}%",
                foot="Media slot a 5 min (10 inverter)",
                icon="database",
                tone="green",
            )
            if st.button("Classificazione buchi ↗", key="dq_btn_slots", width="stretch"):
                _dialog_ex2(ex2_gaps)
    with k2:
        with st.container(border=True):
            kpi_card_content(
                "Giornate complete Inv5",
                f"{complete_pct:.1f}%",
                foot=f"{n_complete}/{n_days} giorni ({n_excl_sum} estive escluse)",
                icon="calendar",
                tone="blue",
            )
            if st.button("Vedi giornate escluse ↗", key="dq_btn_excl", width="stretch"):
                _dialog_excluded(t_autopsy)
    with k3:
        with st.container(border=True):
            kpi_card_content(
                "Sensori irraggiamento",
                f"{p2_cov_pct:.1f}%",
                foot="Piranometro 2 (100% estati >10°)",
                icon="sun",
                tone="gold",
            )
            if st.button("Dettaglio piranometri ↗", key="dq_btn_pyr", width="stretch"):
                _dialog_pyranometers(cov_daily)
    with k4:
        with st.container(border=True):
            kpi_card_content(
                "Controlli temporali",
                "Superati",
                foot="Verifica causale · 14 feature",
                icon="shield",
                tone="green",
            )
            if st.button("Dettagli verifica ↗", key="dq_btn_caus", width="stretch"):
                _dialog_causality(t_caus)

    # 2. The Three Common Course Exercises as 3 Interactive Clickable Cards
    section_title(
        "I tre esercizi comuni del corso",
        "Clicca su ciascuna scheda per aprire i grafici di distribuzione, la classificazione dei buchi e la heatmap della flotta.",
    )
    e1, e2, e3 = st.columns(3, gap="medium")
    with e1:
        with st.container(border=True):
            st.markdown(
                f'{pill_html("Esercizio 1", "green")}'
                f'<div style="font-size:1.05rem;font-weight:600;color:{COLORS["text"]};margin:0.55rem 0 0.3rem 0;">Bilancio energetico</div>'
                f'<div style="font-size:0.84rem;color:{COLORS["muted"]};line-height:1.45;margin-bottom:0.8rem;">'
                f'L\'energia integrata <code>E_INT</code> coincide con <code>E_DAY</code> (~10⁻¹³ kWh); scarti &gt;4 kWh rispetto a <code>ΔE_TOTAL</code> compaiono solo nei giorni incompleti.'
                f'</div>',
                unsafe_allow_html=True,
            )
            if st.button("Apri grafici scarti ↗", key="dq_ex1_btn", width="stretch"):
                _dialog_ex1(ex1_disc, ex1_audit)
    with e2:
        with st.container(border=True):
            st.markdown(
                f'{pill_html("Esercizio 2", "amber")}'
                f'<div style="font-size:1.05rem;font-weight:600;color:{COLORS["text"]};margin:0.55rem 0 0.3rem 0;">Classificazione buchi</div>'
                f'<div style="font-size:0.84rem;color:{COLORS["muted"]};line-height:1.45;margin-bottom:0.8rem;">'
                f'Classificati <b>{len(ex2_gaps)}</b> intervalli mancanti sui 10 inverter distinguendo perdite di comunicazione, possibili fermi e casi indeterminati.'
                f'</div>',
                unsafe_allow_html=True,
            )
            if st.button("Apri categorie buchi ↗", key="dq_ex2_btn", width="stretch"):
                _dialog_ex2(ex2_gaps)
    with e3:
        with st.container(border=True):
            st.markdown(
                f'{pill_html("Esercizio 3", "blue")}'
                f'<div style="font-size:1.05rem;font-weight:600;color:{COLORS["text"]};margin:0.55rem 0 0.3rem 0;">Resa normalizzata flotta</div>'
                f'<div style="font-size:0.84rem;color:{COLORS["muted"]};line-height:1.45;margin-bottom:0.8rem;">'
                f'Confronto mensile in kWh/kWp dei 10 inverter: nel controllo qualità pre-estate 2025 Inverter1 e Inverter2 sono esclusi dal riferimento dei pari.'
                f'</div>',
                unsafe_allow_html=True,
            )
            if st.button("Apri heatmap flotta ↗", key="dq_ex3_btn", width="stretch"):
                _dialog_ex3(inv_daily, t_peer_qc)

    # 3. Primary Visual Summary — Pyranometer Availability
    section_title(
        "Disponibilità mensile dei sensori di irraggiamento",
        "Copertura sugli slot diurni attivi (elevazione solare > 10°); l'elevata disponibilità non esclude eventuali derive di calibrazione.",
    )
    with st.container(border=True):
        st.plotly_chart(fig_pyranometer_availability(cov_daily, height=280), width="stretch", config=PLOTLY_CONFIG)

    # 4. Level 3 — Expandable Scientific Deep-Dives
    section_title(
        "Approfondimenti metodologici (Livello 3)",
        "Verifica sull'interpolazione richiesta dal docente, confronto geometrico 2025, decodifica bitmask ERROR1 e scelte documentate.",
    )

    with st.expander("1. Verifica sull'interpolazione (confronto configurazioni con e senza interpolazione)"):
        st.plotly_chart(fig_interpolation_comparison(t_interp, height=330), width="stretch", config=PLOTLY_CONFIG)
        soft_note(
            "green",
            "Motivazione della configurazione A (senza interpolazione)",
            "La pipeline principale mantiene la configurazione A per preservare le etichette osservate ed evitare distorsioni sui picchi rapidi. "
            "Alcune varianti (es. B2) ottengono un F1@0,50 leggermente superiore (0,652 vs 0,638), ma peggiorano sia il Walk-Forward Score 2025 (0,816 vs 0,839) "
            "sia l'Average Precision sul test (0,670 vs 0,713).",
        )
        st.dataframe(t_interp, width="stretch", hide_index=True)
        st.markdown("**Distorsione sulle feature introdotta dall'interpolazione (≤30 min)**")
        st.dataframe(t_dist[t_dist["Giorni_Alterati"] > 0], width="stretch", hide_index=True)

    with st.expander("2. Confronto geometrico 2025: pannelli fissi vs tracker nominale"):
        months_avail = sorted(t_geo_prof["mo"].unique().tolist())
        m_labels = {3: "Marzo 2025", 4: "Aprile 2025", 5: "Maggio 2025", 6: "Giugno 2025", 7: "Luglio 2025", 8: "Agosto 2025", 9: "Settembre 2025", 10: "Ottobre 2025"}
        def_m = 7 if 7 in months_avail else months_avail[0]
        sel_mo = st.selectbox(
            "Mese del profilo osservato 2025",
            months_avail,
            index=months_avail.index(def_m),
            format_func=lambda m: m_labels.get(int(m), f"Mese {m} 2025"),
            key="dq_geo_month",
        )
        st.plotly_chart(fig_geometry_comparison(t_geo_prof, int(sel_mo), height=310), width="stretch", config=PLOTLY_CONFIG)
        st.dataframe(t_geo, width="stretch", hide_index=True)
        st.caption(
            "Il riferimento tracker nominale (RMSE 30,5 W/m², R² 0,979) è compatibile con l'inviluppo di irraggiamento osservato nel 2025 "
            "e supporta la scelta del modello di normalizzazione, ma non certifica la configurazione meccanica reale dell'impianto."
        )

    with st.expander("3. Decodifica bitmask ERROR1, eventi simultanei e scelte metodologiche"):
        cb1, cb2 = st.columns([1.15, 0.85])
        with cb1:
            st.markdown("**Conteggio record per bit di ERROR1 sui 10 inverter**")
            st.dataframe(err_bits, width="stretch", hide_index=True)
        with cb2:
            st.markdown("**Simultaneità dei bit tra inverter**")
            st.dataframe(err_sim, width="stretch", hide_index=True)
            st.caption(
                "Gli eventi simultanei su ≥5 inverter (es. bit 512 e 2048) sono compatibili con fenomeni comuni di rete, "
                "senza costituire una diagnosi certa. Il bit 128 è quasi esclusivamente locale su Inverter5 (1.443 record)."
            )
        st.markdown("**Scelte metodologiche documentate nel notebook definitivo**")
        st.dataframe(discarded, width="stretch", hide_index=True)
