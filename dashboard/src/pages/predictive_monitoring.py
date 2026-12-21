"""Pagina 3 — Previsioni: simulazione Day-Ahead pulita (zero anticipazioni) e registro retrospettivo."""
from html import escape
import numpy as np
import pandas as pd
import streamlit as st

from src.charts import (
    PLOTLY_CONFIG,
    fig_intraday_5min,
    fig_logit_contributions,
    fig_risk_arc,
    fig_risk_timeline,
)
from src.config import COLORS, FEATURE_INFO
from src.data_loader import load_intraday_selected
from src.icons import icon_svg
from src.metrics import classify_outcome, get_neutral_simulation_presets, get_policy_alarm
from src.ui import outcome_pill_html, page_header, pill_html, soft_note


def _extract_day_drivers(row: pd.Series, feature_vals: dict[str, float]) -> list[dict]:
    items = []
    for col in row.index:
        if not col.startswith("contrib_"):
            continue
        fname = col.replace("contrib_", "")
        val = float(row[col])
        meta = FEATURE_INFO.get(fname, {"short": fname, "plain_pos": fname, "plain_neg": fname, "unit": "", "explain": ""})
        raw_v = feature_vals.get(fname, np.nan)
        val_str = f"{raw_v:.3g} {meta['unit']}".strip() if pd.notna(raw_v) else "imputato su mediana 2025"
        items.append({
            "feature": fname,
            "short": meta["short"],
            "plain": meta["plain_pos"] if val >= 0 else meta["plain_neg"],
            "raw_info": f"{meta['short']} · giorno t: {val_str}",
            "contrib": val,
            "abs_c": abs(val),
        })
    items.sort(key=lambda x: x["abs_c"], reverse=True)
    return items


def _factor_html(item: dict) -> str:
    is_pos = item["contrib"] >= 0
    fg = COLORS["red_text"] if is_pos else COLORS["green"]
    bg = COLORS["red_soft"] if is_pos else COLORS["sage"]
    ico = icon_svg("arrow_up" if is_pos else "arrow_down", fg, 13)
    lbl_dir = "Aumenta rischio" if is_pos else "Riduce rischio"
    return (
        f'<div class="sq-factor">'
        f'<div><div class="sq-factor-title">{escape(item["plain"])}</div>'
        f'<div class="sq-factor-sub">{escape(item["raw_info"])}</div></div>'
        f'<span class="sq-pill" style="background:{bg};color:{fg};">{ico}{lbl_dir}</span>'
        f'</div>'
    )


@st.dialog("Perché questa previsione?", width="large")
def _dialog_explain_day(row: pd.Series, b0: float, feature_vals: dict[str, float], issue_date: str, target_date: str) -> None:
    st.caption(
        f"Contributi effettivi della regressione logistica L2 (14 variabili) calcolati alle 23:55 del {issue_date} "
        f"per la giornata {target_date}. I contributi al log-odds indicano la direzione della stima statistica, "
        "non causalità fisica né punti percentuali di probabilità."
    )
    st.plotly_chart(fig_logit_contributions(row, b0, feature_vals, height=420), width="stretch", config=PLOTLY_CONFIG)

    intra_df = load_intraday_selected()
    if issue_date in set(intra_df["day"].astype(str)):
        st.markdown(f"**Telemetria reale del giorno di emissione t ({issue_date}, già osservata alle 23:55)**")
        st.plotly_chart(
            fig_intraday_5min(intra_df, issue_date, "Telemetria giorno t", show_anomalies=True, height=340),
            width="stretch",
            config=PLOTLY_CONFIG,
        )


def _render_simulation(data: dict, policies: dict) -> None:
    pred_df = data["pred_est26"].copy()
    pred_df["target_date"] = pred_df["target_date"].astype(str)
    pred_df["issue_date"] = pred_df["issue_date"].astype(str)
    cov_df = data["cov_daily"].copy()
    cov_df["date"] = cov_df["date"].astype(str)
    phys_df = data["plant_physics"].copy()
    phys_df["issue_date"] = phys_df["issue_date"].astype(str)
    ep_df = data["episodes"].copy()
    ep_df["day_str"] = ep_df["day"].astype(str).str.slice(0, 10)
    autopsy_df = data["t_autopsy"].copy()
    autopsy_df["Date"] = autopsy_df["Date"].astype(str)
    b0 = float(data["intercepts"]["Estate"])

    summer_calendar = [d.strftime("%Y-%m-%d") for d in pd.date_range("2026-06-01", "2026-08-31", freq="D")]
    pred_map = pred_df.set_index("target_date")
    valid_dates = set(pred_map.index)

    policy_id = st.session_state.get("threshold_policy", "oof_yj")
    policy = policies[policy_id]
    th = float(policy["threshold"])

    # Dynamic presets derived strictly from predicted probability (labeled transparently as retrospective demo examples)
    presets = get_neutral_simulation_presets(pred_df, policy)
    default_date = presets[0]["target_date"] if presets else summer_calendar[0]
    if "sim_target_date" not in st.session_state or st.session_state["sim_target_date"] not in summer_calendar:
        st.session_state["sim_target_date"] = default_date
    if "sim_revealed_date" not in st.session_state:
        st.session_state["sim_revealed_date"] = None

    def _set_date(new_d: str) -> None:
        st.session_state["sim_target_date"] = new_d
        st.session_state["sim_revealed_date"] = None

    def _reset_reveal() -> None:
        st.session_state["sim_revealed_date"] = None

    # Compact Date Navigation Row + Discrete Demo Examples Popover
    cur_date = st.session_state["sim_target_date"]
    cur_idx = summer_calendar.index(cur_date)

    c_prev, c_sel, c_next, c_ex = st.columns([0.55, 2.1, 0.55, 1.3], vertical_alignment="bottom")
    with c_prev:
        st.button("←", disabled=(cur_idx <= 0), on_click=_set_date, args=(summer_calendar[max(cur_idx - 1, 0)],), width="stretch", key="sim_btn_prev", help="Giorno precedente")
    with c_sel:
        st.selectbox(
            "Giornata prevista (t+1 · Estate 2026)",
            summer_calendar,
            format_func=lambda d: d if d in valid_dates else f"{d} · non valutabile",
            key="sim_target_date",
            on_change=_reset_reveal,
        )
    with c_next:
        st.button("→", disabled=(cur_idx >= len(summer_calendar) - 1), on_click=_set_date, args=(summer_calendar[min(cur_idx + 1, len(summer_calendar) - 1)],), width="stretch", key="sim_btn_next", help="Giorno successivo")
    with c_ex:
        with st.popover("Esempi dimostrativi", width="stretch"):
            st.caption(
                "Esempi selezionati retrospettivamente sulla distribuzione estiva solo per facilitare la demo "
                "(non disponibili all'operatore storico). Nessuna etichetta rivela l'esito."
            )
            for pr in presets:
                st.button(
                    f"{pr['label']} · {pr['target_date']} ({pr['prob_raw']*100:.0f}%)",
                    key=f"preset_{pr['target_date']}",
                    on_click=_set_date,
                    args=(pr["target_date"],),
                    width="stretch",
                )

    target_date = st.session_state["sim_target_date"]
    is_revealed = st.session_state.get("sim_revealed_date") == target_date

    # Explicit handling of excluded / incomplete summer dates
    if target_date not in valid_dates:
        auto_row = autopsy_df[autopsy_df["Date"] == target_date]
        cov_row = cov_df[cov_df["date"] == target_date]
        if not auto_row.empty:
            ar = auto_row.iloc[0]
            reason = f"Telemetria incompleta su Inverter5: {int(ar['MissSlots'])} slot a 5 minuti mancanti ({ar['GapWindow']}, buco max {int(ar['MaxGap'])*5} min)."
        elif not cov_row.empty:
            cr = cov_row.iloc[0]
            reason = f"Copertura giornaliera Inverter5 pari al {float(cr['inv5_cov'])*100:.1f}% ({int(cr['missing_light_slots'])} slot diurni mancanti)."
        else:
            reason = "Telemetria incompleta nel benchmark estivo."
        soft_note(
            "amber",
            f"Giornata {target_date} esclusa dal benchmark (non valutabile)",
            f"{reason} Per rigore metodologico questa giornata non viene classificata come normale e non vengono inventate probabilità mancanti.",
        )
        return

    # Strictly day-t information (NO y_true, NO M_peak_next_real, NO summer-wide rank!)
    row = pred_map.loc[target_date]
    issue_date = str(row["issue_date"])
    prob_raw = float(row["prob_raw"])
    alarm = int(row[policy["alarm_col"]]) if policy.get("alarm_col") in row.index else int(prob_raw >= th)

    phys_row = phys_df[phys_df["issue_date"] == issue_date]
    feature_vals = phys_row.iloc[0].to_dict() if not phys_row.empty else {}
    drivers = _extract_day_drivers(row, feature_vals)

    # =========================================================================
    # LEVEL 1 — LARGE PREDICTIVE HERO CARD + TOP 3 FACTORS
    # =========================================================================
    c_main, c_fac = st.columns([1.15, 1.0], gap="medium")
    with c_main:
        with st.container(border=True):
            status_pill = (
                pill_html("Allarme preventivo", "amber", "alert")
                if alarm == 1
                else pill_html("Rischio contenuto", "green", "check")
            )
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.75rem;margin-bottom:0.2rem;">'
                f'<div><div style="font-size:0.8rem;color:{COLORS["muted"]};">Previsione emessa il {escape(issue_date)} alle 23:55</div>'
                f'<div style="font-size:1.38rem;font-weight:600;color:{COLORS["text"]};letter-spacing:-0.02em;">Giornata {escape(target_date)}</div></div>'
                f'{status_pill}</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(fig_risk_arc(prob_raw, th, height=195), width="stretch", config=PLOTLY_CONFIG)

            if alarm == 1:
                guidance = (
                    f"Probabilità stimata ({prob_raw*100:.1f}%) sopra la soglia 2025 ({th*100:.1f}%). "
                    "Consigliato monitoraggio attento di Inverter5 nelle ore di picco e verifica preventiva della ventilazione. "
                    "Indica rischio elevato, non certezza di guasto."
                )
            else:
                guidance = (
                    f"Probabilità stimata ({prob_raw*100:.1f}%) sotto la soglia 2025 ({th*100:.1f}%). "
                    "Nessuna azione straordinaria richiesta; proseguire il monitoraggio ordinario."
                )
            st.markdown(
                f'<div style="font-size:0.86rem;color:{COLORS["muted"]};line-height:1.48;padding:0.4rem 0 0.25rem 0;">{escape(guidance)}</div>',
                unsafe_allow_html=True,
            )

    with c_fac:
        with st.container(border=True):
            st.markdown(
                f'<div style="font-size:1.05rem;font-weight:600;color:{COLORS["text"]};margin-bottom:0.15rem;">Principali fattori della previsione</div>'
                f'<div style="font-size:0.82rem;color:{COLORS["muted"]};margin-bottom:0.75rem;">Le tre variabili con maggiore peso nella stima del {escape(issue_date)}.</div>',
                unsafe_allow_html=True,
            )
            for item in drivers[:3]:
                st.markdown(_factor_html(item), unsafe_allow_html=True)

            st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
            if st.button("Perché questa previsione?", key="sim_explain_btn", width="stretch"):
                _dialog_explain_day(row, b0, feature_vals, issue_date, target_date)

    # =========================================================================
    # STEP 2 — PRIMARY CTA: REVEAL REAL OUTCOME (DAY t+1)
    # =========================================================================
    if not is_revealed:
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        c_s1, c_cta, c_s2 = st.columns([1.4, 1.8, 1.4])
        with c_cta:
            if st.button("Mostra esito reale", type="primary", width="stretch", key="sim_reveal_btn"):
                st.session_state["sim_revealed_date"] = target_date
                st.rerun()
        st.markdown(
            f"<div style='text-align:center;font-size:0.8rem;color:{COLORS['muted']};margin-top:0.35rem;'>"
            f"L'esito reale del {escape(target_date)} è nascosto fino alla conferma.</div>",
            unsafe_allow_html=True,
        )
        return

    # --- REVEALED RETROSPECTIVE VERIFICATION CARD ---
    y_true = int(row["y_true"])
    outcome = classify_outcome(y_true, alarm)
    m_next = float(row["M_peak_next_real"]) if pd.notna(row["M_peak_next_real"]) else float("nan")
    day_eps = ep_df[ep_df["day_str"] == target_date].copy()
    n_eps_day = len(day_eps)

    if n_eps_day > 0:
        first_start = str(day_eps["start"].iloc[0])[11:16]
        last_end = str(day_eps["end"].iloc[-1])[11:16]
        tot_min = int(day_eps["minutes"].sum())
        lead_h = float(day_eps["lead_hours_from_2355"].min())
        ep_val = f"{n_eps_day} episodi"
        ep_sub = f"{first_start}–{last_end} · {tot_min} min"
        lead_val = f"{lead_h:.1f} ore" if alarm == 1 else "N/A"
        lead_sub = "dalle 23:55 al 1° episodio" if alarm == 1 else "allarme non emesso"
    else:
        ep_val = "0 episodi"
        ep_sub = "nessun record bit 128"
        lead_val = "N/A"
        lead_sub = "nessun evento osservato"

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        c_rh, c_hide = st.columns([4.0, 1.1], vertical_alignment="center")
        with c_rh:
            st.markdown(
                f'<div style="display:flex;align-items:center;gap:0.75rem;flex-wrap:wrap;margin-bottom:0.5rem;">'
                f'<span style="font-size:1.12rem;font-weight:600;color:{COLORS["text"]};">Verifica retrospettiva · {escape(target_date)}</span>'
                f'{outcome_pill_html(outcome)}</div>',
                unsafe_allow_html=True,
            )
        with c_hide:
            if st.button("Nascondi esito", key="sim_hide_btn", width="stretch"):
                st.session_state["sim_revealed_date"] = None
                st.rerun()

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Esito osservato", "Evento termico" if y_true == 1 else "Normale")
        m2.metric("Episodi osservati", ep_val, ep_sub, delta_color="off")
        m3.metric("Anticipo segnalazione", lead_val, lead_sub, delta_color="off")
        m4.metric("M_peak osservato (t+1)", f"{m_next:.1f} A eq." if pd.notna(m_next) else "N/D")

        intra_df = load_intraday_selected()
        if target_date in set(intra_df["day"].astype(str)):
            st.plotly_chart(
                fig_intraday_5min(intra_df, target_date, "Telemetria reale giorno t+1", show_anomalies=True, height=360),
                width="stretch",
                config=PLOTLY_CONFIG,
            )
        if n_eps_day > 0:
            disp_ep = pd.DataFrame({
                "Inizio": day_eps["start"].astype(str).str.slice(11, 16),
                "Fine": day_eps["end"].astype(str).str.slice(11, 16),
                "Durata (min)": day_eps["minutes"].astype(int),
                "Nuova insorgenza (≥2h)": day_eps["new_2h"].map(lambda b: "Sì" if bool(b) else "No"),
                "Anticipo dalle 23:55 (ore)": day_eps["lead_hours_from_2355"].round(2),
            })
            st.dataframe(disp_ep, width="stretch", hide_index=True)


def _render_retrospective(data: dict, policies: dict) -> None:
    pred_df = data["pred_est26"].copy()
    policy = policies[st.session_state.get("threshold_policy", "oof_yj")]

    soft_note(
        "blue",
        "Vista retrospettiva · Benchmark Estate 2026 (86 giornate valutabili)",
        "Questa vista mostra insieme previsioni ed esiti reali dell'intera Estate 2026 ed è separata dalla modalità Simulazione.",
    )
    with st.container(border=True):
        st.plotly_chart(fig_risk_timeline(pred_df, policy, height=345), width="stretch", config=PLOTLY_CONFIG)

    pred_df["alarm"] = get_policy_alarm(pred_df, policy)
    pred_df["code"] = [classify_outcome(int(yt), int(al)) for yt, al in zip(pred_df["y_true"], pred_df["alarm"])]
    label_map = {
        "TP": "Anomalia anticipata",
        "FP": "Falso allarme",
        "FN": "Anomalia mancata",
        "TN": "Normale confermata",
    }
    pred_df["Esito"] = pred_df["code"].map(label_map)

    c1, c2 = st.columns([2, 1.5])
    with c1:
        sel_cat = st.selectbox("Filtra esito", ["Tutte le giornate (86)", "Anomalia anticipata", "Falso allarme", "Anomalia mancata", "Normale confermata"], key="retro_filter")
    with c2:
        sort_by = st.selectbox("Ordina per", ["Cronologico", "Probabilità decrescente"], key="retro_sort")

    view = pred_df if sel_cat == "Tutte le giornate (86)" else pred_df[pred_df["Esito"] == sel_cat]
    view = view.sort_values("prob_raw", ascending=False) if sort_by == "Probabilità decrescente" else view.sort_values("target_date")

    disp = pd.DataFrame({
        "Emissione (t)": view["issue_date"],
        "Prevista (t+1)": view["target_date"],
        "Prob. grezza (%)": (view["prob_raw"] * 100.0).round(1),
        "Allarme": view["alarm"].map({1: "Sì", 0: "No"}),
        "Osservato": view["y_true"].map({1: "Anomalia", 0: "Normale"}),
        "Classificazione": view["Esito"],
        "M_peak reale (t+1)": view["M_peak_next_real"].round(1),
    })
    st.dataframe(disp, width="stretch", hide_index=True, height=390)


def render(data: dict, policies: dict) -> None:
    page_header(
        "Previsione Day-Ahead",
        "Simulazione storica emessa alle 23:55 del giorno precedente per anticipare eventi termici su Inverter5.",
    )

    # Single compact control bar: Mode switch + Shared 2025 Threshold toggle
    if "pred_mode" not in st.session_state:
        st.session_state["pred_mode"] = "sim"
    if "pred_th_ctrl" not in st.session_state:
        st.session_state["pred_th_ctrl"] = st.session_state.get("threshold_policy", "oof_yj")

    def _sync_th_from_pred() -> None:
        val = st.session_state["pred_th_ctrl"]
        if val is not None:
            st.session_state["threshold_policy"] = val
            st.session_state["eval_th_ctrl"] = val

    # Keep widget synced if threshold changed on Prestazioni page
    if st.session_state["pred_th_ctrl"] != st.session_state.get("threshold_policy", "oof_yj"):
        st.session_state["pred_th_ctrl"] = st.session_state["threshold_policy"]

    c_m, c_th = st.columns([2.2, 2.3], vertical_alignment="center")
    with c_m:
        mode = st.segmented_control(
            "Modalità",
            options=["sim", "retro"],
            format_func=lambda m: "Simulazione" if m == "sim" else "Registro retrospettivo",
            selection_mode="single",
            label_visibility="collapsed",
            key="pred_mode",
        )
        if mode is None:
            mode = "sim"
    with c_th:
        st.segmented_control(
            "Soglia 2025",
            options=["oof_yj", "raw50"],
            format_func=lambda k: policies[k]["short"],
            selection_mode="single",
            label_visibility="collapsed",
            key="pred_th_ctrl",
            on_change=_sync_th_from_pred,
        )

    st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
    if mode == "sim":
        _render_simulation(data, policies)
    else:
        _render_retrospective(data, policies)
