"""Pagina 4 — Prestazioni: sintesi operativa essenziale + Valutazione tecnica separata."""
import pandas as pd
import streamlit as st

from src.charts import (
    PLOTLY_CONFIG,
    fig_bootstrap_forest,
    fig_calibration_curve,
    fig_confusion_matrix_human,
    fig_family_importance,
    fig_feature_importance,
    fig_operational_benchmarks,
    fig_oracles_comparison,
    fig_roc_pr_curves,
)
from src.config import CHANNEL_META, COLORS, FEATURE_INFO
from src.metrics import (
    average_precision,
    brier_score,
    classify_outcome,
    confusion_counts,
    episode_metrics_for_predictions,
    get_policy_alarm,
    roc_auc,
)
from src.ui import kpi_card_content, page_header, section_title, soft_note


def render(data: dict, policies: dict) -> None:
    pred_df = data["pred_est26"].copy()
    oof_df = data["oof_est25"].copy()
    ep_df = data["episodes"].copy()
    fi_df = data["feat_imp"].copy()
    bench_df = data["t_benchmarks"].copy()
    boot_df = data["t_bootstrap"].copy()
    det_df = data["t_det_base"].copy()
    tvt_df = data["t_primary_tvt"].copy()
    folds_df = data["t_folds_est"].copy()
    all9_df = data["t_all9_est"].copy()
    vif_df = data["t_vif"].copy()
    hist_df = data["t_hist_14v13"].copy()

    page_header(
        "Prestazioni del modello",
        "Affidabilità della regressione logistica L2 (14 variabili) sul benchmark storico Estate 2026.",
    )

    # Shared contextual threshold toggle (synced with Previsioni!) + Level-1 / Technical view switcher
    if "eval_view" not in st.session_state:
        st.session_state["eval_view"] = "ops"
    if "eval_th_ctrl" not in st.session_state:
        st.session_state["eval_th_ctrl"] = st.session_state.get("threshold_policy", "oof_yj")

    def _sync_th_from_eval() -> None:
        val = st.session_state["eval_th_ctrl"]
        if val is not None:
            st.session_state["threshold_policy"] = val
            st.session_state["pred_th_ctrl"] = val

    if st.session_state["eval_th_ctrl"] != st.session_state.get("threshold_policy", "oof_yj"):
        st.session_state["eval_th_ctrl"] = st.session_state["threshold_policy"]

    c_v, c_th = st.columns([2.2, 2.3], vertical_alignment="center")
    with c_v:
        view_mode = st.segmented_control(
            "Vista",
            options=["ops", "tech"],
            format_func=lambda v: "Sintesi operativa" if v == "ops" else "Valutazione tecnica",
            selection_mode="single",
            label_visibility="collapsed",
            key="eval_view",
        )
        if view_mode is None:
            view_mode = "ops"
    with c_th:
        st.segmented_control(
            "Soglia 2025",
            options=["oof_yj", "raw50"],
            format_func=lambda k: policies[k]["short"],
            selection_mode="single",
            label_visibility="collapsed",
            key="eval_th_ctrl",
            on_change=_sync_th_from_eval,
        )

    pol_id = st.session_state.get("threshold_policy", "oof_yj")
    pol_active = policies[pol_id]
    pol_yj = policies["oof_yj"]
    pol_50 = policies["raw50"]

    cm_active = confusion_counts(pred_df["y_true"], get_policy_alarm(pred_df, pol_active))
    cm_yj = confusion_counts(pred_df["y_true"], get_policy_alarm(pred_df, pol_yj))
    cm_50 = confusion_counts(pred_df["y_true"], get_policy_alarm(pred_df, pol_50))
    ep_m = episode_metrics_for_predictions(pred_df, ep_df, get_policy_alarm(pred_df, pol_active))

    ap_val = average_precision(pred_df["y_true"], pred_df["prob_raw"])
    auc_val = roc_auc(pred_df["y_true"], pred_df["prob_raw"])
    brier_raw = brier_score(pred_df["y_true"], pred_df["prob_raw"])
    brier_platt = brier_score(pred_df["y_true"], pred_df["prob_platt25"])
    n_test = len(pred_df)
    n_pos = int(pred_df["y_true"].sum())

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    # =========================================================================
    # VIEW 1 — SINTESI OPERATIVA (CLEAN, IMMEDIATE 5-SECOND CLARITY)
    # =========================================================================
    if view_mode == "ops":
        k1, k2, k3, k4 = st.columns(4, gap="medium")
        with k1:
            with st.container(border=True):
                kpi_card_content(
                    "Anomalie individuate",
                    f"{cm_active['TP']} / {n_pos}",
                    foot=f"Recall giornaliero {cm_active['Rec']*100:.1f}% ({cm_active['FN']} mancate)",
                    icon="check",
                    tone="green",
                )
        with k2:
            with st.container(border=True):
                fp_note = (
                    f"−{cm_50['FP'] - cm_yj['FP']} vs soglia 0,50"
                    if pol_id == "oof_yj"
                    else f"+{cm_50['FP'] - cm_yj['FP']} vs Youden 2025"
                )
                kpi_card_content(
                    "Falsi allarmi",
                    f"{cm_active['FP']}",
                    foot=f"Precision {cm_active['Prec']*100:.1f}% · {fp_note}",
                    icon="alert",
                    tone="amber",
                )
        with k3:
            with st.container(border=True):
                kpi_card_content(
                    "Episodi rilevati",
                    f"{ep_m['ep_recall']*100:.2f}%",
                    foot=f"{ep_m['n_episodes_hit']} su {ep_m['n_episodes']} episodi a 5 min",
                    icon="activity",
                    tone="green",
                )
        with k4:
            with st.container(border=True):
                kpi_card_content(
                    "Anticipo medio",
                    f"{ep_m['lead_mean_h']:.2f}",
                    unit="ore",
                    foot=f"Dalle 23:55 sui {ep_m['n_episodes_hit']} episodi rilevati",
                    icon="clock",
                    tone="blue",
                )

        section_title(
            "Esiti sul benchmark e confronto con le baseline",
            f"Test retrospettivo Estate 2026: {n_test} giornate complete ({n_pos} anomale, {n_test - n_pos} normali). Addestramento: Estate 2025 (85 giornate).",
        )
        c_cm, c_bm = st.columns([0.95, 1.15], gap="medium")
        with c_cm:
            with st.container(border=True):
                st.markdown(f"<div style='font-weight:600;font-size:0.95rem;margin-bottom:0.2rem;'>Esiti decisionali · {pol_active['short']}</div>", unsafe_allow_html=True)
                st.plotly_chart(
                    fig_confusion_matrix_human(int(cm_active["TP"]), int(cm_active["FP"]), int(cm_active["FN"]), int(cm_active["TN"]), height=305),
                    width="stretch",
                    config=PLOTLY_CONFIG,
                )
        with c_bm:
            with st.container(border=True):
                st.markdown("<div style='font-weight:600;font-size:0.95rem;margin-bottom:0.2rem;'>Confronto modelli operativi (solo dati giorno t)</div>", unsafe_allow_html=True)
                st.plotly_chart(fig_operational_benchmarks(bench_df, height=305), width="stretch", config=PLOTLY_CONFIG)

        soft_note(
            "green",
            "Impatto della soglia Youden 2025",
            f"La soglia determinata sulla validazione storica 2025 ({pol_yj['threshold']:.4f}) riduce i falsi allarmi "
            f"da {cm_50['FP']} a {cm_yj['FP']} preservando la stessa copertura ({cm_yj['TP']}/{n_pos} giornate anomale e "
            f"{ep_m['n_episodes_hit']}/{ep_m['n_episodes']} episodi). Per curve ROC/PR, validazione Walk-Forward, coefficienti e bootstrap seleziona «Valutazione tecnica» in alto.",
        )
        return

    # =========================================================================
    # VIEW 2 — VALUTAZIONE TECNICA (SCIENTIFIC METRICS, CURVES & EXPLAINABILITY)
    # =========================================================================
    t1, t2, t3, t4 = st.columns(4, gap="medium")
    with t1:
        with st.container(border=True):
            kpi_card_content("Average Precision", f"{ap_val:.4f}", foot="Indipendente dalla soglia · base 20,9%", icon="bar", tone="green")
    with t2:
        with st.container(border=True):
            kpi_card_content("ROC-AUC", f"{auc_val:.4f}", foot="Indipendente dalla soglia · Est26", icon="bar", tone="blue")
    with t3:
        with st.container(border=True):
            kpi_card_content("F1-score giornaliero", f"{cm_active['F1']:.4f}", foot=f"Precision {cm_active['Prec']*100:.2f}% · Recall {cm_active['Rec']*100:.2f}%", icon="check", tone="green")
    with t4:
        with st.container(border=True):
            kpi_card_content("Brier Score", f"{brier_raw:.4f}", foot=f"Calibrato Platt25: {brier_platt:.4f}", icon="shield", tone="slate")

    section_title("Curve diagnostiche e calibrazione", "Valutazione sull'intero intervallo delle soglie (Validation Walk-Forward 2025 vs Test Estate 2026).")
    with st.container(border=True):
        st.plotly_chart(fig_roc_pr_curves(oof_df, pred_df, policies, height=340), width="stretch", config=PLOTLY_CONFIG)
        st.caption(
            "Nota: Average Precision (0,7134) è calcolata a gradini (Precision × ΔRecall, definizione scikit-learn), "
            "che può differire dall'area trapezoidale. La calibrazione Platt25 è stimata sul solo 2025 OOF."
        )

    section_title("Importanza delle 4 famiglie di variabili", "Peso relativo dei coefficienti standardizzati (importanza predittiva statistica, non causalità).")
    c_fam, c_cal = st.columns([1.15, 0.95], gap="medium")
    with c_fam:
        with st.container(border=True):
            st.markdown("<div style='font-weight:600;font-size:0.93rem;margin-bottom:0.2rem;'>Importanza per famiglia di variabili</div>", unsafe_allow_html=True)
            st.plotly_chart(fig_family_importance(fi_df, height=275), width="stretch", config=PLOTLY_CONFIG)
    with c_cal:
        with st.container(border=True):
            st.markdown("<div style='font-weight:600;font-size:0.93rem;margin-bottom:0.2rem;'>Calibrazione (probabilità grezze vs Platt25)</div>", unsafe_allow_html=True)
            st.plotly_chart(fig_calibration_curve(pred_df, height=275), width="stretch", config=PLOTLY_CONFIG)

    # Level 3 — Deep Scientific Expanders
    section_title("Approfondimenti metodologici (Livello 3)", "Validazione cronologica Walk-Forward, coefficienti dei 14 predittori, bootstrap, oracoli controfattuali e analisi errori.")

    with st.expander("1. Validazione Walk-Forward 2025 (5 fold), Training vs Validation vs Test e Stress Test ALL9"):
        st.markdown("**Confronto Training (Estate 2025), Validation OOF (2025) e Test retrospettivo (Estate 2026)**")
        st.dataframe(tvt_df, width="stretch", hide_index=True)
        cf1, cf2 = st.columns(2)
        with cf1:
            st.markdown("**5 fold cronologici Walk-Forward 2025 (WF Score = 0,8390)**")
            st.dataframe(folds_df, width="stretch", hide_index=True)
        with cf2:
            st.markdown("**Stress test ALL9 (tutti i 9 pari senza filtro QC)**")
            st.dataframe(all9_df[all9_df["Split"].str.startswith("3. Test")], width="stretch", hide_index=True)

    with st.expander("2. Coefficienti standardizzati delle 14 variabili, stabilità nei fold e selezione (17f / 14f / 13f)"):
        st.plotly_chart(fig_feature_importance(fi_df, height=430), width="stretch", config=PLOTLY_CONFIG)
        gloss = []
        for _, r in fi_df.iterrows():
            f = str(r["Feature"])
            meta = FEATURE_INFO.get(f, {"short": f, "explain": ""})
            ch = CHANNEL_META.get(str(r["Canale_Fisico"]), {"short": str(r["Canale_Fisico"])})["short"]
            gloss.append({
                "Variabile": f,
                "Descrizione": meta["short"],
                "Famiglia": ch,
                "β (Est25)": round(float(r["Beta_Full"]), 3),
                "SD fold": round(float(r["Fold_SD"]), 3),
                "Segno": f"{int(round(float(r['Sign_Agreement'])*5))}/5",
                "Significato": meta["explain"],
            })
        st.dataframe(pd.DataFrame(gloss), width="stretch", hide_index=True)
        cv1, cv2 = st.columns(2)
        with cv1:
            st.markdown("**Confronto storico 2025 (17f vs 14f vs 13f)**")
            st.dataframe(hist_df, width="stretch", hide_index=True)
        with cv2:
            st.markdown("**Audit collinearità VIF 2025**")
            st.dataframe(vif_df[["Feature", "Beta_17f_Est25", "VIF_2025", "CorrelataCon", "Esito"]], width="stretch", hide_index=True, height=250)

    with st.expander("3. Intervalli Bootstrap 7g, Oracoli diagnostici (controfattuali) e Regole deterministiche"):
        st.caption("Gli oracoli diagnostici utilizzano grandezze future del giorno t+1 non disponibili al momento della previsione.")
        co1, co2 = st.columns(2)
        with co1:
            st.plotly_chart(fig_bootstrap_forest(boot_df, height=285), width="stretch", config=PLOTLY_CONFIG)
        with co2:
            st.plotly_chart(fig_oracles_comparison(bench_df, height=285), width="stretch", config=PLOTLY_CONFIG)
        st.markdown("**Regole deterministiche della traccia su Estate 2026**")
        st.dataframe(det_df, width="stretch", hide_index=True)

    with st.expander("4. Analisi degli errori e distinzione tra nuove insorgenze e continuazioni"):
        pred_df["alarm"] = get_policy_alarm(pred_df, pol_active)
        pred_df["outcome"] = [classify_outcome(int(yt), int(al)) for yt, al in zip(pred_df["y_true"], pred_df["alarm"])]
        rows_sub = []
        for lbl, mask in [
            ("Nuove insorgenze (ieri normale · Today_state = 0)", pred_df["today_state"] == 0.0),
            ("Continuazioni (ieri anomalo · Today_state = 1)", pred_df["today_state"] == 1.0),
        ]:
            sub = pred_df[mask]
            c_sub = confusion_counts(sub["y_true"], sub["alarm"])
            rows_sub.append({
                "Regime giorno t": lbl,
                "Giorni": len(sub),
                "Positivi reali": int(sub["y_true"].sum()),
                "Individuate": c_sub["TP"],
                "Falsi allarmi": c_sub["FP"],
                "Mancate": c_sub["FN"],
                "Recall": f"{c_sub['Rec']*100:.1f}%" if int(sub["y_true"].sum()) > 0 else "N/D",
                "Precision": f"{c_sub['Prec']*100:.1f}%" if (c_sub["TP"] + c_sub["FP"]) > 0 else "N/D",
            })
        st.dataframe(pd.DataFrame(rows_sub), width="stretch", hide_index=True)

        errs = pred_df[pred_df["outcome"].isin(["FN", "FP"])].sort_values(["outcome", "prob_raw"], ascending=[True, False])
        if not errs.empty:
            st.dataframe(
                pd.DataFrame({
                    "Errore": errs["outcome"].map({"FN": "Anomalia mancata", "FP": "Falso allarme"}),
                    "Data prevista": errs["target_date"],
                    "Prob. grezza (%)": (errs["prob_raw"] * 100.0).round(1),
                    "Ieri anomalo": errs["today_state"].map({1.0: "Sì", 0.0: "No"}),
                    "M_peak reale (t+1)": errs["M_peak_next_real"].round(1),
                    "Principali driver giorno t": errs["top3_logit_drivers"],
                }),
                width="stretch",
                hide_index=True,
            )
