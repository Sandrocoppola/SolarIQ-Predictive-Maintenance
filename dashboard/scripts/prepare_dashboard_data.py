"""Read-only data packager for SolarIQ — Predictive Maintenance & Analytics.

Imports the frozen artifacts produced by `ISBI_C2_Notebook_Estivo (1).ipynb`
(from `ISBI_C2_Consegna_Estiva.zip` or `isbi_c2_consegna_estiva/`) into
`solariq_dashboard/data/`, and extracts purely descriptive/observational tables
from `Smart_city_datasert.zip` (Esercizi 1-3, ERROR1 decode, per-inverter daily
energy/anomalies, pyranometer availability, and real 5-minute telemetry for
anomalous days and Summer 2026).

Does NOT retrain or alter any predictive model, feature, threshold, or metric.
"""
import argparse
import json
import shutil
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

DASH_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = DASH_DIR.parent
OUT_DATA = DASH_DIR / "data"

TZ = "Europe/Rome"
INV_COLS = [
    "datetime_utc", "device_name",
    "P_AC", "I_AC1", "I_AC2", "I_AC3", "T_WR1",
    "ERROR1", "E_INT", "E_INT_N", "E_DAY", "E_TOTAL",
]
SEN_COLS = ["datetime_utc", "device_name", "SRAD"]


def load_raw_parquet(zip_path: Path, kind: str, cols: list[str]) -> pd.DataFrame:
    suffix = f"{kind}-MWXXS.parquet"
    frames = []
    if zip_path.is_file() and zip_path.suffix == ".zip":
        with ZipFile(zip_path) as zouter:
            inner_zips = sorted(n for n in zouter.namelist() if n.endswith(".zip") and "__MACOSX" not in n)
            if inner_zips:
                for inner in inner_zips:
                    with ZipFile(BytesIO(zouter.read(inner))) as z:
                        for n in sorted(z.namelist()):
                            if n.endswith(suffix) and "__MACOSX" not in n:
                                frames.append(pd.read_parquet(BytesIO(z.read(n)), columns=cols))
            else:
                for n in sorted(zouter.namelist()):
                    if n.endswith(suffix) and "__MACOSX" not in n:
                        frames.append(pd.read_parquet(BytesIO(zouter.read(n)), columns=cols))
    elif (zip_path / "year=2025.zip").exists():
        for yr in ("year=2025.zip", "year=2026.zip"):
            with ZipFile(zip_path / yr) as z:
                for n in sorted(z.namelist()):
                    if n.endswith(suffix) and "__MACOSX" not in n:
                        frames.append(pd.read_parquet(BytesIO(z.read(n)), columns=cols))
    else:
        for fp in sorted(zip_path.rglob(suffix)):
            if "__MACOSX" not in str(fp):
                frames.append(pd.read_parquet(fp, columns=cols))
    assert frames, f"Nessun file {suffix} trovato in {zip_path}"
    df = pd.concat(frames, ignore_index=True)
    df["datetime_utc"] = pd.to_datetime(df["datetime_utc"], utc=True)
    assert not df.duplicated(["datetime_utc", "device_name"]).any(), f"Duplicati in {kind}"
    return df


def solar_envelope_italy(ts_index: pd.DatetimeIndex) -> pd.Series:
    z = ts_index.tz_convert("UTC")
    h = z.hour.to_numpy() + z.minute.to_numpy() / 60.0
    g = 2 * np.pi / 365.25 * (z.day_of_year.to_numpy() - 1 + (h - 12.0) / 24.0)
    eq = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    dec = (
        0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g)
        - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g)
        - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g)
    )
    elevs = [
        np.rad2deg(np.arcsin(np.clip(
            np.sin(np.deg2rad(lat)) * np.sin(dec)
            + np.cos(np.deg2rad(lat)) * np.cos(dec) * np.cos(np.deg2rad((h * 60 + eq + 4 * lon) / 4 - 180)),
            -1.0, 1.0,
        )))
        for lat in (35.0, 41.5, 48.0)
        for lon in (6.0, 12.5, 19.0)
    ]
    return pd.Series(np.max(elevs, axis=0), index=ts_index)


def get_runs(mask: pd.Series):
    a = np.asarray(mask, dtype=bool)
    edges = np.diff(np.r_[False, a, False].astype(np.int8))
    return list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1) - 1))


def clean_and_sync_estiva(consegna_src: Path) -> None:
    """Clean target data/ directory (removing any legacy artifacts) and import ISBI_C2_Consegna_Estiva."""
    if OUT_DATA.exists():
        shutil.rmtree(OUT_DATA)
    (OUT_DATA / "tables").mkdir(parents=True, exist_ok=True)

    if consegna_src.is_file() and consegna_src.suffix == ".zip":
        with ZipFile(consegna_src) as zf:
            for member in zf.namelist():
                if member.endswith("/") or "__MACOSX" in member:
                    continue
                parts = Path(member).parts
                if parts[0] == "dashboard_data":
                    target = OUT_DATA / Path(*parts[1:])
                elif parts[0] == "tables":
                    target = OUT_DATA / "tables" / Path(*parts[1:])
                elif parts[0] == "archive_discarded_experiments":
                    target = OUT_DATA / Path(*parts[1:])
                else:
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(zf.read(member))
    else:
        for fp in (consegna_src / "dashboard_data").glob("*"):
            if fp.is_file():
                shutil.copy2(fp, OUT_DATA / fp.name)
        for fp in (consegna_src / "tables").glob("*.csv"):
            shutil.copy2(fp, OUT_DATA / "tables" / fp.name)
        shutil.copy2(
            consegna_src / "archive_discarded_experiments" / "archivio_esperimenti_scartati.csv",
            OUT_DATA / "archivio_esperimenti_scartati.csv",
        )

    # Verify definitive Summer-only L2 Logistic Regression identity
    kpi_json = json.loads((OUT_DATA / "dashboard_kpi_summary.json").read_text(encoding="utf-8"))
    assert "Regressione logistica L2" in kpi_json["model_name"], f"Modello inatteso: {kpi_json['model_name']}"
    assert "features_Annuale_16" not in kpi_json, "Trovati residui annuali nel JSON!"
    assert not (OUT_DATA / "dashboard_daily_predictions_Annuale26.csv").exists()

    # Recover exact logit intercept b0 from frozen Estate26 predictions & 14 feature contributions
    df_est = pd.read_csv(OUT_DATA / "dashboard_daily_predictions_Estate26.csv")
    c_cols = [c for c in df_est.columns if c.startswith("contrib_")]
    assert len(c_cols) == 14, f"Attese 14 colonne contrib_, trovate {len(c_cols)}"
    p = np.clip(df_est["prob_raw"].to_numpy(float), 1e-12, 1 - 1e-12)
    b0_vec = np.log(p / (1.0 - p)) - df_est[c_cols].sum(axis=1).to_numpy(float)
    assert float(np.max(np.abs(b0_vec - np.median(b0_vec)))) < 1e-8, "Incoerenza ricostruzione intercetta b0!"
    intercepts = {"Estate": float(np.median(b0_vec))}
    (OUT_DATA / "model_intercepts.json").write_text(json.dumps(intercepts, indent=2), encoding="utf-8")
    print(f"Imported definitive Summer artifacts from {consegna_src.name} | b0 = {intercepts['Estate']:.6f}")


def extract_descriptive_datasets(raw_zip: Path) -> None:
    inv_raw = load_raw_parquet(raw_zip, "inverters", INV_COLS)
    sen_raw = load_raw_parquet(raw_zip, "sensors", SEN_COLS)

    first_day = inv_raw["datetime_utc"].min().tz_convert(TZ).normalize()
    last_day = inv_raw["datetime_utc"].max().tz_convert(TZ).normalize()
    expected_ts = pd.date_range(
        first_day.tz_convert("UTC"),
        (last_day + pd.DateOffset(days=1)).tz_convert("UTC") - pd.Timedelta(minutes=5),
        freq="5min",
    )
    idx = expected_ts.tz_convert(TZ)
    calendar = pd.date_range(idx.min().normalize(), idx.max().normalize(), freq="D")
    day = idx.normalize()

    def to_wide(df: pd.DataFrame, col: str) -> pd.DataFrame:
        return df.pivot(index="datetime_utc", columns="device_name", values=col).reindex(expected_ts).astype("float64").set_axis(idx)

    W = {c: to_wide(inv_raw, c) for c in INV_COLS if c not in ("datetime_utc", "device_name")}
    rad_raw = to_wide(sen_raw, "SRAD")
    del inv_raw, sen_raw

    all9 = sorted([c for c in W["P_AC"].columns if c != "Inverter5"])
    sol_env = solar_envelope_italy(idx)
    p_all = W["P_AC"].div(1000.0).where(W["P_AC"] >= 0)
    p5 = p_all["Inverter5"]
    peer_kw = p_all[all9].median(axis=1).where(p_all[all9].notna().sum(axis=1) >= 5)
    peer_frac = peer_kw / 96.75
    night = sol_env.lt(-4) & ~p5.gt(1) & ~peer_kw.gt(1)
    light = ~night

    # Identical pyranometer cleaning & fusion from Notebook Estivo
    r = rad_raw.copy()
    for col in r:
        s = r[col]
        r[col] = s.mask(s.lt(0) | s.gt(1500) | (night & s.gt(20)))
    for col, other in [("Piranometro 1", "Piranometro 2"), ("Piranometro 2", "Piranometro 1")]:
        s = r[col]
        ref_adj = pd.concat([s.groupby(day).shift(1), s.groupby(day).shift(-1)], axis=1).max(axis=1, skipna=False)
        peer_ref = (peer_frac.groupby(day).shift(1) + peer_frac.groupby(day).shift(-1)) / 2.0
        corrob = r[other].notna() & r[other].sub(s).abs().le(150)
        spike = (s - ref_adj).gt(400) & s.gt(2.5 * ref_adj.clip(lower=30)) & peer_frac.sub(peer_ref).abs().lt(0.08) & peer_ref.gt(0.03) & ~corrob
        r[col] = s.mask(spike)
    a_r, b_r = r["Piranometro 1"], r["Piranometro 2"]
    disagree = a_r.notna() & b_r.notna() & a_r.sub(b_r).abs().gt(100)
    proxy_rad = peer_frac * 1000.0 / 0.85
    plausible = lambda s: s.sub(proxy_rad).abs().le(250 + 0.75 * proxy_rad)
    gross = lambda s: s.sub(proxy_rad).abs().gt(350 + 1.25 * proxy_rad)
    choose_a = disagree & peer_frac.gt(0.05) & plausible(a_r) & gross(b_r)
    choose_b = disagree & peer_frac.gt(0.05) & plausible(b_r) & gross(a_r)
    ambiguous = disagree & ~choose_a & ~choose_b
    rad = b_r.combine_first(a_r).mask(ambiguous).where(~choose_a, a_r)
    active = light & (p5.gt(1) | peer_kw.gt(1) | rad.gt(30))

    err = W["ERROR1"]
    valid_err = err.notna() & err.ge(0) & err.mod(1).eq(0)
    err_int = err.where(valid_err, 0).astype("int64")
    flag128_all = ((err_int & 128) != 0) & valid_err
    flag = flag128_all["Inverter5"].astype(float).where(valid_err["Inverter5"])

    # 1) ERROR1 bit-by-bit decode (Slide 22)
    bits_diag = [1, 16, 128, 256, 512, 1024, 2048, 32768]
    flags_bits = {b: ((err_int & b) != 0) & valid_err for b in bits_diag}
    bits_df = pd.DataFrame({f"bit_{b}": f.sum().astype(int) for b, f in flags_bits.items()})
    bits_df.index.name = "device"
    bits_df.reset_index().to_csv(OUT_DATA / "data_quality_error1_bits.csv", index=False)

    sim_df = pd.DataFrame({
        f"bit_{b}": {
            "timestamp_attivi": int(f.any(axis=1).sum()),
            "simultanei_ge2_inv": int(f.sum(axis=1).ge(2).sum()),
            "eventi_rete_ge5_inv": int(f.sum(axis=1).ge(5).sum()),
        }
        for b, f in flags_bits.items()
    }).T.reset_index().rename(columns={"index": "bit"})
    sim_df.to_csv(OUT_DATA / "data_quality_error1_simultaneous.csv", index=False)

    # 2) Esercizio 1 — Energy reconstruction audit + discrepancy distribution
    e_int, e_day, e_total = W["E_INT"], W["E_DAY"], W["E_TOTAL"]
    daily_e_sum = e_int.resample("D").sum(min_count=1).reindex(calendar)
    daily_e_day = e_day.resample("D").max().reindex(calendar)
    last_tot = e_total[(idx.hour == 23) & (idx.minute == 55)].copy()
    last_tot.index = last_tot.index.normalize()
    daily_cov_e = e_int.notna().resample("D").mean().eq(1).reindex(calendar)

    e_cmp = pd.concat({
        "E_INT_sum": daily_e_sum.stack(future_stack=True),
        "E_DAY_max": daily_e_day.stack(future_stack=True),
        "E_TOTAL_diff": last_tot.reindex(calendar).diff().stack(future_stack=True),
        "Cov_100": daily_cov_e.stack(future_stack=True),
    }, axis=1)
    e_cmp["abs_err_EDAY"] = (e_cmp["E_INT_sum"] - e_cmp["E_DAY_max"]).abs()
    e_cmp["abs_err_ETOT"] = (e_cmp["E_INT_sum"] - e_cmp["E_TOTAL_diff"]).abs()
    ex1_summary = []
    for cov_val, grp in e_cmp.groupby("Cov_100"):
        ex1_summary.append({
            "Cov_100": bool(cov_val),
            "Label": "Copertura 100% (giorni completi)" if cov_val else "Copertura <100% (giorni incompleti)",
            "count_EDAY": int(grp["abs_err_EDAY"].count()),
            "mean_err_EDAY_kWh": float(grp["abs_err_EDAY"].mean()),
            "median_err_EDAY_kWh": float(grp["abs_err_EDAY"].median()),
            "p95_err_EDAY_kWh": float(grp["abs_err_EDAY"].quantile(0.95)),
            "count_ETOT": int(grp["abs_err_ETOT"].count()),
            "mean_err_ETOT_kWh": float(grp["abs_err_ETOT"].mean()),
            "median_err_ETOT_kWh": float(grp["abs_err_ETOT"].median()),
            "p95_err_ETOT_kWh": float(grp["abs_err_ETOT"].quantile(0.95)),
        })
    pd.DataFrame(ex1_summary).to_csv(OUT_DATA / "data_quality_ex1_energy_audit.csv", index=False)

    # Discrepancy bins for clear visual chart in Page 5 (Esercizio 1)
    disc_bins = [-0.01, 0.5, 1.5, 2.5, 4.0, 10.0, np.inf]
    disc_lbls = ["0–0,5 kWh", "0,5–1,5 kWh", "1,5–2,5 kWh", "2,5–4,0 kWh", "4,0–10 kWh", ">10 kWh"]
    disc_rows = []
    for cov_val, grp in e_cmp.dropna(subset=["abs_err_ETOT"]).groupby("Cov_100"):
        b = pd.cut(grp["abs_err_ETOT"], bins=disc_bins, labels=disc_lbls)
        vc = b.value_counts().reindex(disc_lbls, fill_value=0)
        tot = max(int(vc.sum()), 1)
        for lbl in disc_lbls:
            disc_rows.append({
                "Cov_100": bool(cov_val),
                "Gruppo": "Copertura 100%" if cov_val else "Copertura <100%",
                "Fascia_scarto": lbl,
                "Conteggio": int(vc[lbl]),
                "Quota": float(vc[lbl] / tot),
            })
    pd.DataFrame(disc_rows).to_csv(OUT_DATA / "data_quality_ex1_discrepancies.csv", index=False)

    # 3) Esercizio 2 — Gap classification
    gap_rows = []
    for dev in sorted(e_int.columns):
        en, ct = e_int[dev], e_total[dev]
        for l, h in get_runs(en.isna()):
            delta = ct.iloc[h + 1] - ct.iloc[l - 1] if (l > 0 and h + 1 < len(ct)) else np.nan
            edge = en.iloc[h + 1] if h + 1 < len(en) else np.nan
            msrad = rad.iloc[l:h + 1].max()
            if pd.notna(delta) and pd.notna(edge) and delta > max(edge, 0.0) + 0.1:
                kind = "Probabile perdita comunicazione"
            elif pd.notna(delta) and abs(delta) <= 0.1 and pd.notna(msrad) and msrad > 100:
                kind = "Possibile fermo"
            else:
                kind = "Indeterminato"
            gap_rows.append((dev, idx[l].strftime("%Y-%m-%d %H:%M"), idx[h].strftime("%Y-%m-%d %H:%M"), 5 * (h - l + 1), delta, msrad, kind))
    gaps_df = pd.DataFrame(gap_rows, columns=["Device", "Start", "End", "Minutes", "Delta_E_TOTAL", "Max_SRAD", "Class"])
    gaps_df.to_csv(OUT_DATA / "data_quality_ex2_gaps.csv", index=False)

    # 4) Daily energy, normalized yield & bit128 anomalies by inverter (powers Page 1 & Page 2 filters!)
    norm_e = W["E_INT_N"]
    comp_all = norm_e.notna().resample("D").mean().eq(1).all(axis=1).reindex(calendar)
    yd_norm = norm_e.resample("D").sum(min_count=1).reindex(calendar)
    fleet_med_norm = yd_norm.median(axis=1).replace(0, np.nan)
    rel_yield = yd_norm.div(fleet_med_norm, axis=0).where(comp_all, np.nan)
    p_max_d = p_all.resample("D").max().reindex(calendar)
    t_max_d = W["T_WR1"].where(W["T_WR1"] > 0).resample("D").max().reindex(calendar)
    i_max_inv = np.maximum(
        np.maximum(W["I_AC1"].where(W["I_AC1"] >= 0).fillna(-1), W["I_AC2"].where(W["I_AC2"] >= 0).fillna(-1)),
        W["I_AC3"].where(W["I_AC3"] >= 0).fillna(-1),
    ).where(W["I_AC1"].notna() | W["I_AC2"].notna() | W["I_AC3"].notna()).resample("D").max().reindex(calendar)
    bit128_daily = flag128_all.resample("D").sum().reindex(calendar).fillna(0).astype(int)

    inv_rows = []
    devices_sorted = sorted(daily_e_sum.columns, key=lambda s: int(s.replace("Inverter", "")))
    for dev in devices_sorted:
        inv_rows.append(pd.DataFrame({
            "date": calendar.strftime("%Y-%m-%d"),
            "device": dev,
            "e_int_kwh": daily_e_sum[dev].to_numpy(float),
            "e_int_n_kwh_kwp": yd_norm[dev].to_numpy(float),
            "rel_yield": rel_yield[dev].to_numpy(float),
            "cov_100": daily_cov_e[dev].to_numpy(bool),
            "p_max_kw": p_max_d[dev].to_numpy(float),
            "t_max_c": t_max_d[dev].to_numpy(float),
            "i_max_a": i_max_inv[dev].to_numpy(float),
            "bit128_slots": bit128_daily[dev].to_numpy(int),
        }))
    pd.concat(inv_rows, ignore_index=True).to_csv(OUT_DATA / "plant_daily_energy_by_inverter.csv", index=False)

    # 5) Daily coverage, pyranometer availability & plant totals (659 days)
    day_light_mask = active & (sol_env > 10)
    def day_cov_on_mask(series: pd.Series) -> pd.Series:
        num = (series.notna() & day_light_mask).resample("D").sum()
        den = day_light_mask.resample("D").sum().replace(0, np.nan)
        return (num / den).reindex(calendar)

    positive = flag.eq(1)
    daily_cov_inv5 = flag.notna().resample("D").mean().reindex(calendar)
    daily_cov_plant = e_int.notna().mean(axis=1).resample("D").mean().reindex(calendar)
    daily_samples = positive.resample("D").sum().reindex(calendar)
    state_today = pd.Series(np.nan, index=calendar)
    state_today.loc[daily_cov_inv5.eq(1)] = 0.0
    state_today.loc[daily_samples.gt(0)] = 1.0

    cov_df = pd.DataFrame({
        "date": calendar.strftime("%Y-%m-%d"),
        "inv5_cov": daily_cov_inv5.to_numpy(float),
        "plant_cov": daily_cov_plant.to_numpy(float),
        "missing_light_slots": (flag.isna() & light).resample("D").sum().reindex(calendar).to_numpy(int),
        "p1_day_cov": day_cov_on_mask(a_r).to_numpy(float),
        "p2_day_cov": day_cov_on_mask(b_r).to_numpy(float),
        "rad_day_cov": day_cov_on_mask(rad).to_numpy(float),
        "srad_mean_day": rad.where(day_light_mask).resample("D").mean().reindex(calendar).to_numpy(float),
        "srad_max_day": rad.where(light).resample("D").max().reindex(calendar).to_numpy(float),
        "plant_e_mwh": daily_e_sum.sum(axis=1, min_count=1).div(1000.0).to_numpy(float),
        "t5_max_c": t_max_d["Inverter5"].to_numpy(float),
        "t_peer_max_c": t_max_d[all9].median(axis=1).to_numpy(float),
        "p5_max_kw": p_max_d["Inverter5"].to_numpy(float),
        "i5_max_a": i_max_inv["Inverter5"].to_numpy(float),
        "state_today": state_today.to_numpy(float),
        "n_bit128_slots": daily_samples.to_numpy(int),
        "excluded_day": state_today.isna().to_numpy(bool),
    })
    cov_df.to_csv(OUT_DATA / "plant_daily_coverage_and_pyranometers.csv", index=False)

    # 6) Real 5-minute intraday daylight telemetry (05:00-21:30) for:
    #    - ALL anomalous days across 2025 & 2026 (powers Page 2 episode inspection)
    #    - ALL Summer 2026 days 2026-05-31..2026-08-31 (powers Page 3 Day-Ahead simulation t & t+1)
    anom_days = set(calendar[state_today.eq(1.0)].strftime("%Y-%m-%d"))
    est26_days = set(pd.date_range("2026-05-31", "2026-08-31", freq="D").strftime("%Y-%m-%d"))
    keep_days = anom_days | est26_days

    day_str_idx = day.strftime("%Y-%m-%d")
    hhmm_idx = idx.strftime("%H:%M")
    m_keep = day_str_idx.isin(keep_days) & (hhmm_idx >= "05:00") & (hhmm_idx <= "21:30")

    t_peer_5m = W["T_WR1"][all9].where(W["T_WR1"][all9] > 0).median(axis=1)
    i5_5m = pd.concat([W[c]["Inverter5"].where(W[c]["Inverter5"] >= 0) for c in ("I_AC1", "I_AC2", "I_AC3")], axis=1).max(axis=1)
    intra = pd.DataFrame({
        "ts": idx[m_keep].strftime("%Y-%m-%d %H:%M"),
        "day": day_str_idx[m_keep],
        "p5_kw": np.round(p5[m_keep].to_numpy(float), 2),
        "peer_kw_scaled": np.round((peer_kw[m_keep] * (116.1 / 96.75)).to_numpy(float), 2),
        "t5_c": np.round(W["T_WR1"]["Inverter5"][m_keep].where(W["T_WR1"]["Inverter5"][m_keep] > 0).to_numpy(float), 2),
        "t_peer_c": np.round(t_peer_5m[m_keep].to_numpy(float), 2),
        "i5_a": np.round(i5_5m[m_keep].to_numpy(float), 2),
        "srad": np.round(rad[m_keep].to_numpy(float), 1),
        "flag128": flag[m_keep].fillna(-1).astype(int).to_numpy(),
    })
    intra_path = OUT_DATA / "intraday_5min_selected.csv.gz"
    intra.to_csv(intra_path, index=False, compression="gzip")
    print(f"Extracted descriptive datasets to {OUT_DATA}: intraday_5min_selected.csv.gz = {intra_path.stat().st_size/1024:.1f} KB ({len(keep_days)} days, {len(intra):,} rows)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Importa gli artefatti definitivi di ISBI_C2_Notebook_Estivo per SolarIQ.")
    parser.add_argument(
        "--consegna",
        type=Path,
        default=ROOT_DIR / "ISBI_C2_Consegna_Estiva.zip" if (ROOT_DIR / "ISBI_C2_Consegna_Estiva.zip").exists() else ROOT_DIR / "isbi_c2_consegna_estiva",
        help="Percorso a ISBI_C2_Consegna_Estiva.zip oppure alla cartella isbi_c2_consegna_estiva/",
    )
    parser.add_argument(
        "--raw-zip",
        type=Path,
        default=ROOT_DIR / "Smart_city_datasert.zip",
        help="Percorso all'archivio grezzo Smart_city_datasert.zip (o cartella year=2025.zip / year=2026.zip)",
    )
    args = parser.parse_args()
    assert args.consegna.exists(), f"Artefatti definitivi non trovati: {args.consegna}"
    assert args.raw_zip.exists(), f"Dataset grezzo non trovato: {args.raw_zip}"

    clean_and_sync_estiva(args.consegna)
    extract_descriptive_datasets(args.raw_zip)
    print("DONE — SolarIQ data/ aggiornato al 100% dal notebook estivo definitivo!")


if __name__ == "__main__":
    main()
