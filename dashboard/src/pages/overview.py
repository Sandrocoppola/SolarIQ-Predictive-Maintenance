"""Pagina 1 — Panoramica: hero fotografica, KPI essenziali, produzione e flotta inverter cliccabile."""
import pandas as pd
import streamlit as st

from src.charts import (
    PLOTLY_CONFIG,
    fig_device_monthly_yield,
    fig_inverter_anomaly_comparison,
    fig_inverter_yield_ranking,
    fig_production_timeline,
)
from src.config import COLORS, PERIOD_FULL_LABELS, PERIOD_OPTIONS, PLANT_INFO
from src.metrics import filter_df_by_period
from src.ui import (
    kpi_card_content,
    load_asset_data_uri,
    pill_html,
    render_plant_hero,
    section_title,
    soft_note,
)


@st.dialog("Energia prodotta, potenza installata e resa normalizzata", width="large")
def _dialog_energy(inv_f: pd.DataFrame, period_label: str) -> None:
    st.caption(f"Periodo selezionato: {period_label}")
    st.markdown(
        """
- **Potenza installata (`kWp`)** è una caratteristica statica dell'impianto (`987,3 kWp` totali; `116,1 kWp` su Inverter5, `96,75 kWp` su ciascuno degli altri nove).
- **Energia prodotta (`MWh`)** dipende sia dalla taglia dell'inverter sia dalla stagione e dall'irraggiamento del periodo scelto.
- **Resa normalizzata (`kWh/kWp`)** rende confrontabili inverter di taglia diversa; il rapporto alla mediana di flotta attenua le condizioni meteo condivise senza eliminarle completamente.
        """
    )
    st.plotly_chart(fig_inverter_yield_ranking(inv_f, height=320), width="stretch", config=PLOTLY_CONFIG)


@st.dialog("Copertura della telemetria nel periodo", width="large")
def _dialog_coverage(cov_f: pd.DataFrame, period_label: str) -> None:
    slot_pct = float(cov_f["plant_cov"].mean()) * 100.0 if "plant_cov" in cov_f.columns else float(cov_f["inv5_cov"].mean()) * 100.0
    n_tot = len(cov_f)
    n_ok = int((~cov_f["excluded_day"].astype(bool)).sum())
    n_excl = n_tot - n_ok
    complete_pct = (n_ok / n_tot * 100.0) if n_tot else 0.0

    c1, c2, c3 = st.columns(3)
    c1.metric("Copertura media slot (10 inverter)", f"{slot_pct:.1f}%")
    c2.metric("Giornate complete Inverter5", f"{n_ok} / {n_tot} ({complete_pct:.1f}%)")
    c3.metric("Giornate escluse (incomplete)", f"{n_excl}")

    st.caption(
        f"Periodo: {period_label}. La copertura degli slot (a passo 5 minuti) e la percentuale di giornate complete "
        "misurano aspetti distinti: anche un singolo buco diurno fa escludere la giornata dalla modellazione per preservare il ground truth."
    )
    excl = cov_f[cov_f["excluded_day"].astype(bool)]
    if not excl.empty:
        disp = pd.DataFrame({
            "Data": excl["date"],
            "Copertura Inv5 (%)": (excl["inv5_cov"] * 100.0).round(1),
            "Slot luce mancanti": excl["missing_light_slots"].astype(int),
        })
        st.dataframe(disp, width="stretch", hide_index=True, height=220)


@st.dialog("Scheda dispositivo", width="large")
def _dialog_device(device: str, inv_all: pd.DataFrame, inv_f: pd.DataFrame, peer_qc: pd.DataFrame, period_label: str) -> None:
    kwp = PLANT_INFO["inv5_kwp"] if device == "Inverter5" else PLANT_INFO["peer_kwp"]
    sub_f = inv_f[inv_f["device"] == device]
    sub_ok = sub_f[sub_f["cov_100"] == True]
    e_mwh = float(sub_f["e_int_kwh"].sum()) / 1000.0 if not sub_f.empty else 0.0
    med_y = float(sub_ok["e_int_n_kwh_kwp"].median()) if not sub_ok.empty else float("nan")
    med_rel = float(sub_ok["rel_yield"].median()) if not sub_ok.empty else float("nan")
    slots128 = int(sub_f["bit128_slots"].sum()) if "bit128_slots" in sub_f.columns else 0
    days128 = int((sub_f["bit128_slots"] > 0).sum()) if "bit128_slots" in sub_f.columns else 0
    cov_days = int(sub_ok.shape[0])
    tot_days = int(sub_f.shape[0])

    uri = load_asset_data_uri("industrial_inverter_field.webp")
    if uri:
        st.markdown(
            f'<div style="position:relative;height:126px;border-radius:16px;overflow:hidden;margin-bottom:0.9rem;">'
            f'<div style="position:absolute;inset:0;background:url(\'{uri}\') center/cover;"></div>'
            f'<div style="position:absolute;inset:0;background:linear-gradient(95deg,#FFFFFF 0%,rgba(255,255,255,0.92) 48%,rgba(255,255,255,0.22) 100%);"></div>'
            f'<div style="position:relative;z-index:2;padding:1.1rem 1.3rem;">'
            f'<div style="font-size:1.35rem;font-weight:600;color:{COLORS["text"]};">{device}</div>'
            f'<div style="font-size:0.86rem;color:{COLORS["muted"]};">Potenza nominale {kwp:.2f} kWp · Periodo: {period_label}</div>'
            f'</div>'
            f'<div style="position:absolute;right:10px;bottom:8px;z-index:2;font-size:0.68rem;color:#FFF;background:rgba(28,34,30,0.48);padding:2px 8px;border-radius:999px;">Immagine illustrativa</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    else:
        st.subheader(f"{device} ({kwp:.2f} kWp)")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Energia periodo", f"{e_mwh:.1f} MWh")
    c2.metric("Resa mediana", f"{med_y:.2f} kWh/kWp" if pd.notna(med_y) else "N/D")
    c3.metric("Eventi bit 128", f"{slots128} slot ({days128} g)")
    c4.metric("Giorni completi", f"{cov_days} / {tot_days}")

    qc_row = peer_qc[peer_qc["device_name"] == device]
    if device == "Inverter5":
        soft_note(
            "amber",
            "Dispositivo target della manutenzione predittiva",
            "Inverter5 gestisce 116,1 kWp (+20% rispetto agli altri 9 inverter) e concentra la quasi totalità degli eventi termici ERROR1 & 128.",
        )
    elif not qc_row.empty and not bool(qc_row.iloc[0]["pass_QC"]):
        dev_pct = (float(qc_row.iloc[0]["med_rel_yield"]) - 1.0) * 100.0
        soft_note(
            "amber",
            "Escluso dal riferimento pari (Controllo qualità pre-estate 2025)",
            f"Nel periodo QC pre-estate 2025 mostra una resa relativa di {dev_pct:+.2f}% rispetto alla mediana di flotta. "
            "Merita verifica tecnica, senza costituire una diagnosi certa di guasto.",
        )
    else:
        rel_txt = f"{(med_rel - 1.0) * 100:+.2f}%" if pd.notna(med_rel) else "N/D"
        soft_note(
            "green",
            "Inverter del gruppo di riferimento (PEERS_PRE25)",
            f"Scarto mediano di resa rispetto alla flotta nel periodo selezionato: {rel_txt}.",
        )

    st.markdown("**Andamento mensile della resa relativa rispetto alla mediana di flotta (tutto il periodo)**")
    st.plotly_chart(fig_device_monthly_yield(inv_all, device, height=225), width="stretch", config=PLOTLY_CONFIG)


def render(data: dict) -> None:
    cov_all = data["cov_daily"]
    inv_all = data["inv_daily"]
    peer_qc = data["t_peer_qc"]

    d_min = str(cov_all["date"].min())
    d_max = str(cov_all["date"].max())

    # 1. Compact Industrial Photovoltaic Hero Card
    render_plant_hero(
        eyebrow="Impianto fotovoltaico industriale · Analisi storica",
        title="Panoramica impianto",
        description="Produzione energetica, stato storico dei dieci inverter e individuazione delle principali criticità operative.",
        meta_items=[
            ("Potenza", f"{PLANT_INFO['total_kwp']:.1f} kWp"),
            ("Flotta", f"{PLANT_INFO['n_inverters']} inverter"),
            ("Inverter5", f"{PLANT_INFO['inv5_kwp']:.1f} kWp"),
            ("Storico", f"{d_min} → {d_max}"),
        ],
    )

    # 2. Clean Period Filter Bar
    period_labels = dict(PERIOD_OPTIONS)
    if "ov_period" not in st.session_state:
        st.session_state["ov_period"] = "all"

    c_p, c_sp = st.columns([3.0, 2.0], vertical_alignment="center")
    with c_p:
        period_key = st.segmented_control(
            "Periodo",
            options=[k for k, _ in PERIOD_OPTIONS],
            format_func=lambda k: period_labels[k],
            selection_mode="single",
            label_visibility="collapsed",
            key="ov_period",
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
    inv_f = filter_df_by_period(inv_all, "date", period_key)
    if cov_f.empty or inv_f.empty:
        st.warning("Nessun dato disponibile nel periodo selezionato.")
        return

    # Compute period metrics
    tot_mwh = float(cov_f["plant_e_mwh"].sum())
    mean_mwh = float(cov_f["plant_e_mwh"].mean())
    slot_cov_pct = float(cov_f["plant_cov"].mean()) * 100.0 if "plant_cov" in cov_f.columns else float(cov_f["inv5_cov"].mean()) * 100.0
    eval_mask = ~cov_f["excluded_day"].astype(bool)
    n_eval = int(eval_mask.sum())
    n_tot = len(cov_f)
    complete_pct = (n_eval / n_tot * 100.0) if n_tot else 0.0
    n_anom_days = int((cov_f.loc[eval_mask, "state_today"] == 1.0).sum())

    by_dev = inv_f.groupby("device", as_index=False)["bit128_slots"].sum().sort_values("bit128_slots", ascending=False)
    top_dev = str(by_dev.iloc[0]["device"])
    top_slots = int(by_dev.iloc[0]["bit128_slots"])
    all_slots = int(by_dev["bit128_slots"].sum())
    top_share = (top_slots / all_slots * 100.0) if all_slots > 0 else 0.0

    # 3. Four Essential KPI Cards (Level 1 + Clickable Level 2 dialogs)
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        with st.container(border=True):
            kpi_card_content(
                "Energia prodotta",
                f"{tot_mwh:,.1f}".replace(",", " ").replace(".", ","),
                unit="MWh",
                foot=f"Media {mean_mwh:.2f} MWh/giorno su {n_tot} giorni".replace(".", ","),
                icon="zap",
                tone="green",
            )
            if st.button("Resa e confronto ↗", key="ov_btn_energy", width="stretch"):
                _dialog_energy(inv_f, PERIOD_FULL_LABELS[period_key])
    with k2:
        with st.container(border=True):
            kpi_card_content(
                "Potenza installata",
                f"{PLANT_INFO['total_kwp']:.1f}".replace(".", ","),
                unit="kWp",
                foot="Inverter5: 116,1 kWp · altri 9: 96,75 kWp",
                icon="sun",
                tone="gold",
            )
            if st.button("Architettura flotta ↗", key="ov_btn_plant", width="stretch"):
                _dialog_energy(inv_f, PERIOD_FULL_LABELS[period_key])
    with k3:
        with st.container(border=True):
            kpi_card_content(
                "Disponibilità telemetria",
                f"{slot_cov_pct:.1f}%",
                foot=f"Slot 5 min · {n_eval}/{n_tot} giorni completi ({complete_pct:.1f}%)",
                icon="shield",
                tone="blue",
            )
            if st.button("Dettaglio copertura ↗", key="ov_btn_cov", width="stretch"):
                _dialog_coverage(cov_f, PERIOD_FULL_LABELS[period_key])
    with k4:
        with st.container(border=True):
            kpi_card_content(
                "Inverter più critico",
                top_dev,
                foot=(
                    f"{n_anom_days} giornate anomale · {top_share:.0f}% eventi bit 128"
                    if all_slots > 0
                    else "Nessun evento termico nel periodo"
                ),
                icon="alert",
                tone="red" if n_anom_days > 0 else "green",
            )
            if st.button(f"Scheda {top_dev} ↗", key="ov_btn_topdev", width="stretch"):
                _dialog_device(top_dev, inv_all, inv_f, peer_qc, PERIOD_FULL_LABELS[period_key])

    # 4. Wide Primary Production Chart
    section_title(
        "Andamento della produzione energetica",
        "Energia giornaliera complessiva dell'impianto; i punti rossi evidenziano le giornate con evento termico su Inverter5.",
    )
    with st.container(border=True):
        c_t, c_tog = st.columns([3.5, 1.5], vertical_alignment="center")
        with c_t:
            st.markdown(f"<div style='font-size:0.86rem;color:{COLORS['muted']};'>Serie giornaliera reale senza smoothing · {PERIOD_FULL_LABELS[period_key]}</div>", unsafe_allow_html=True)
        with c_tog:
            show_srad = st.toggle("Mostra irraggiamento", value=False, key="ov_show_srad")
        st.plotly_chart(fig_production_timeline(cov_f, show_srad=show_srad, height=330), width="stretch", config=PLOTLY_CONFIG)

    # 5. Interactive Visual 10-Inverter Fleet Selector (Clickable device cards!)
    section_title(
        "Flotta dei 10 inverter",
        "Seleziona un inverter per aprire la scheda con energia, resa normalizzata, anomalie e andamento mensile.",
    )
    inv_ok = inv_f[inv_f["cov_100"] == True]
    med_yield = inv_ok.groupby("device")["e_int_n_kwh_kwp"].median().to_dict() if not inv_ok.empty else {}
    med_rel = inv_ok.groupby("device")["rel_yield"].median().to_dict() if not inv_ok.empty else {}
    slots_map = inv_f.groupby("device")["bit128_slots"].sum().to_dict()
    qc_pass = peer_qc.set_index("device_name")["pass_QC"].to_dict()

    devices_ordered = [f"Inverter{i}" for i in range(1, 11)]
    for row_devs in [devices_ordered[:5], devices_ordered[5:]]:
        cols = st.columns(5, gap="small")
        for col, dev in zip(cols, row_devs):
            with col:
                with st.container(border=True):
                    y_val = med_yield.get(dev)
                    r_val = med_rel.get(dev)
                    sl = int(slots_map.get(dev, 0))
                    if dev == "Inverter5":
                        tag_html = pill_html("Focus termico", "red")
                    elif not qc_pass.get(dev, True):
                        tag_html = pill_html("Attenzione QC", "amber")
                    else:
                        tag_html = pill_html("Riferimento", "green")
                    y_txt = f"{y_val:.2f} kWh/kWp" if pd.notna(y_val) else "N/D"
                    r_txt = f"{(r_val - 1.0)*100:+.1f}% vs flotta" if pd.notna(r_val) else "N/D"
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">'
                        f'<span style="font-weight:600;font-size:0.93rem;color:{COLORS["text"]};">{dev}</span>'
                        f'{tag_html}</div>'
                        f'<div style="font-size:1.25rem;font-weight:500;color:{COLORS["text"]};">{y_txt}</div>'
                        f'<div style="font-size:0.77rem;color:{COLORS["muted"]};margin:0.15rem 0 0.55rem 0;">{r_txt} · {sl} slot bit 128</div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("Scheda ↗", key=f"ov_dev_{dev}", width="stretch"):
                        _dialog_device(dev, inv_all, inv_f, peer_qc, PERIOD_FULL_LABELS[period_key])

    # 6. Clean Side-by-Side Comparison (Normalized yield + Anomaly concentration)
    section_title(
        "Confronto sintetico tra inverter",
        "Resa mediana normalizzata (giorni completi) e distribuzione degli eventi termici nel periodo selezionato.",
    )
    c_l, c_r = st.columns(2, gap="medium")
    with c_l:
        with st.container(border=True):
            st.markdown(f"<div style='font-weight:600;font-size:0.95rem;margin-bottom:0.2rem;'>Resa normalizzata (kWh/kWp)</div>", unsafe_allow_html=True)
            st.plotly_chart(fig_inverter_yield_ranking(inv_f, height=320), width="stretch", config=PLOTLY_CONFIG)
    with c_r:
        with st.container(border=True):
            st.markdown(f"<div style='font-weight:600;font-size:0.95rem;margin-bottom:0.2rem;'>Concentrazione eventi ERROR1 & 128</div>", unsafe_allow_html=True)
            st.plotly_chart(fig_inverter_anomaly_comparison(inv_f, height=320), width="stretch", config=PLOTLY_CONFIG)
