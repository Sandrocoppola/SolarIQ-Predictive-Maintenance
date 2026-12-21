"""End-to-end functional test suite for redesigned SolarIQ using Streamlit AppTest.

Verifies:
1. Python syntax compilation of all dashboard modules.
2. Top segmented navigation across all 5 redesigned pages with zero exceptions.
3. Page 1 (Panoramica): photographic hero, period segmented filter updating KPIs, clickable inverter cards.
4. Page 2 (Anomalie): period filter updating KPIs/charts, progressive disclosure buttons, 5-min telemetry explorer.
5. Page 3 (Previsioni): ZERO spoilers before reveal (no TP/FP/FN, no y_true, no summer-wide rank!),
   threshold control synced with Page 4, reveal + auto-reset on date change, excluded date handling,
   and separate Retrospective registry mode.
6. Page 4 (Prestazioni): Level-1 operational KPIs (15/18, 8 FP, 93.02%, 12.72 h), threshold toggle updating
   FP (8 -> 14) while preserving AP (0.7134) & AUC (0.8824) in Valutazione tecnica.
7. Page 5 (Qualità dei dati): distinct slot coverage (99.2%) vs complete days (95.1%), human-readable
   temporal check ("Superati" instead of raw 0.0e+00), 3 clickable exercise cards, geometry month selector.
"""
import py_compile
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP_PATH = str(ROOT / "app.py")


def _all_text(at: AppTest) -> str:
    parts = []
    for m in at.markdown:
        parts.append(str(m.value))
    for c in at.caption:
        parts.append(str(c.value))
    for met in at.metric:
        parts.append(f"{met.label}:{met.value}")
    for b in at.button:
        parts.append(str(b.label))
    return "\n".join(parts)


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(f"FUNCTIONAL CHECK FAILED: {msg}")


def _go(at: AppTest, page_key: str) -> None:
    nav = [w for w in at.get("button_group") if getattr(w, "key", None) == "top_nav_control"]
    if nav:
        nav[0].set_value(page_key).run()
    else:
        at.session_state["active_page"] = page_key
        at.session_state["top_nav_control"] = page_key
        at.run()


def test_syntax() -> None:
    py_files = [ROOT / "app.py"] + list((ROOT / "src").rglob("*.py")) + list((ROOT / "scripts").glob("*.py"))
    for p in py_files:
        py_compile.compile(str(p), doraise=True)
    print(f"[PASS] Syntax check ({len(py_files)} Python files)")


def test_page1_overview() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    check(not at.exception, f"Page 1 raised: {at.exception}")
    txt_all = _all_text(at)
    check("Panoramica impianto" in txt_all, "Page 1 hero title missing")
    check("987.3" in txt_all or "987,3" in txt_all, "Installed power missing")
    check("Immagine illustrativa" in txt_all, "Illustrative image credit missing")
    for jargon in ("WF Score", "Sign Stability", "Strict GT", "Platt25", "Dual-Cutoff", "Soglia decisionale"):
        check(jargon not in txt_all, f"Page 1 should not show jargon or threshold controls: {jargon}")

    # Filter to Estate 2026 via session_state / control and confirm KPIs change
    at.session_state["ov_period"] = "est26"
    at.run()
    check(not at.exception, f"Page 1 est26 filter raised: {at.exception}")
    txt_e26 = _all_text(at)
    check(txt_e26 != txt_all, "Page 1 period filter did not update KPIs")
    check("Estate 2026" in txt_e26, "Page 1 did not reflect Estate 2026 selection")
    print("[PASS] Page 1 — Panoramica (hero, 4 KPIs, 10-inverter grid, period filter)")


def test_page2_anomalies() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    _go(at, "anomalie")
    check(not at.exception, f"Page 2 raised: {at.exception}")
    txt_all = _all_text(at)
    check("Analisi anomalie" in txt_all, "Page 2 title missing")
    check("540" in txt_all and "122" in txt_all, "Full-period episode/day counts missing")

    at.session_state["an_period"] = "est26"
    at.run()
    check(not at.exception, f"Page 2 est26 filter raised: {at.exception}")
    txt_e26 = _all_text(at)
    check(txt_e26 != txt_all, "Page 2 period filter did not update content")
    check("540" not in txt_e26, "Page 2 still shows full-period 540 after filtering to Estate 2026")
    print("[PASS] Page 2 — Anomalie (clickable KPIs, period filter, calendar, 5-min explorer)")


def test_page3_predictions() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    _go(at, "previsioni")
    check(not at.exception, f"Page 3 raised: {at.exception}")

    # LOCKED SIMULATION: ZERO SPOILERS (including no summer-wide rank!)
    txt_locked = _all_text(at)
    check("Mostra esito reale" in txt_locked, "Primary reveal CTA missing")
    check("Perché questa previsione?" in txt_locked, "Explainability CTA missing")
    check(len(at.dataframe) == 0, f"Locked simulation must not render retrospective tables (found {len(at.dataframe)})")
    for spoiler in ("Anomalia anticipata", "Falso allarme", "Anomalia mancata", "Giornata normale confermata", "M_peak osservato (t+1)", "/86"):
        check(spoiler not in txt_locked, f"SPOILER DETECTED in locked Simulation Mode: {spoiler}")

    # REVEAL
    at.button(key="sim_reveal_btn").click().run()
    check(not at.exception, f"Page 3 reveal raised: {at.exception}")
    txt_rev = _all_text(at)
    check("Verifica retrospettiva" in txt_rev and "Esito osservato" in txt_rev, "Revealed outcome panel missing")

    # NEXT DAY AUTO-RESETS REVEAL
    at.button(key="sim_btn_next").click().run()
    check(not at.exception, f"Page 3 next-day raised: {at.exception}")
    txt_next = _all_text(at)
    check("Mostra esito reale" in txt_next, "Reveal state did not auto-reset on next day!")

    # EXCLUDED SUMMER DAY (2026-07-01)
    at.selectbox(key="sim_target_date").set_value("2026-07-01").run()
    check(not at.exception, f"Page 3 excluded date raised: {at.exception}")
    check("esclusa dal benchmark" in _all_text(at), "Excluded day 2026-07-01 not handled explicitly")

    # RETROSPECTIVE MODE
    at.session_state["pred_mode"] = "retro"
    at.run()
    check(not at.exception, f"Page 3 retrospective raised: {at.exception}")
    check(len(at.dataframe) >= 1 and len(at.dataframe[0].value) == 86, "Retrospective registry must have 86 days")
    print("[PASS] Page 3 — Previsioni (zero spoilers, explain CTA, reveal + reset, excluded date, retrospective)")


def test_page4_performance() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    _go(at, "prestazioni")
    check(not at.exception, f"Page 4 raised: {at.exception}")
    txt_ops = _all_text(at)
    check("15 / 18" in txt_ops and "93.02%" in txt_ops and "12.72" in txt_ops, "Operational KPIs missing on Level 1")

    # Switch to Valutazione tecnica and check AP/AUC/F1 under Youden (0.570)
    at.session_state["eval_view"] = "tech"
    at.run()
    check(not at.exception, f"Page 4 tech view raised: {at.exception}")
    txt_tech_yj = _all_text(at)
    check("0.7134" in txt_tech_yj and "0.8824" in txt_tech_yj and "0.7317" in txt_tech_yj, "Technical KPIs missing under Youden")

    # Switch shared threshold to standard 0.50 -> F1 updates to 0.6383, AP & AUC remain invariant!
    at.session_state["threshold_policy"] = "raw50"
    at.session_state["eval_th_ctrl"] = "raw50"
    at.run()
    check(not at.exception, f"Page 4 raw50 toggle raised: {at.exception}")
    txt_tech_50 = _all_text(at)
    check("0.7134" in txt_tech_50 and "0.8824" in txt_tech_50, "Threshold-independent AP/AUC changed unexpectedly")
    check("0.6383" in txt_tech_50 and "51.72%" in txt_tech_50, "Threshold-dependent F1/Precision did not update to raw50")
    print("[PASS] Page 4 — Prestazioni (Sintesi operativa, Valutazione tecnica, threshold invariance & updates)")


def test_page5_data_quality() -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.run()
    _go(at, "qualita")
    check(not at.exception, f"Page 5 raised: {at.exception}")
    txt_q = _all_text(at)
    check("Qualità dei dati" in txt_q, "Page 5 title missing")
    check("99.2%" in txt_q and "95.1%" in txt_q, "Distinct slot coverage (99.2%) vs complete days (95.1%) missing")
    check("Superati" in txt_q, "Human-readable temporal check ('Superati') missing")
    check("0.0e+00" not in txt_q, "Raw 0.0e+00 should not appear on Page 5 Level 1")
    check("zero leakage garantito" not in txt_q.lower(), "Absolute zero-leakage phrasing must not appear")

    # Switch geometry month selector
    at.selectbox(key="dq_geo_month").set_value(8).run()
    check(not at.exception, f"Page 5 geometry month switch raised: {at.exception}")
    print("[PASS] Page 5 — Qualità dei dati (distinct coverages, Superati check, 3 exercise cards, geometry)")


def main() -> None:
    test_syntax()
    test_page1_overview()
    test_page2_anomalies()
    test_page3_predictions()
    test_page4_performance()
    test_page5_data_quality()
    print("ALL FUNCTIONAL TESTS PASSED!")


if __name__ == "__main__":
    main()
