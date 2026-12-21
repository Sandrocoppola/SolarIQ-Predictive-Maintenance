"""Luminous Apple-inspired Plotly visualizations for SolarIQ (WCAG 2.2 AA verified)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.config import CHANNEL_META, COLORS, FEATURE_INFO, SEMANTIC
from src.metrics import classify_outcome, get_policy_alarm, pr_curve_points, roc_curve_points

# Minimal Plotly toolbar keeping only genuinely useful actions (Reset & Download PNG)
PLOTLY_CONFIG = {
    "displayModeBar": "hover",
    "displaylogo": False,
    "modeBarButtonsToRemove": [
        "zoom2d",
        "pan2d",
        "select2d",
        "lasso2d",
        "zoomIn2d",
        "zoomOut2d",
        "autoScale2d",
        "hoverClosestCartesian",
        "hoverCompareCartesian",
        "toggleSpikelines",
    ],
}


def apply_solariq_layout(
    fig: go.Figure,
    height: int = 360,
    title: str = "",
    show_legend: bool = True,
    legend_y: float = 1.06,
    margin: dict | None = None,
) -> go.Figure:
    has_title = bool(title and str(title).strip())
    m = margin or dict(l=52, r=22, t=64 if has_title else 36, b=44)
    title_cfg = (
        dict(
            text=title,
            x=0.0,
            xanchor="left",
            y=0.98,
            font=dict(size=14, color=COLORS["text"], family="-apple-system, BlinkMacSystemFont, Inter, sans-serif"),
        )
        if has_title
        else dict(text="")
    )
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="-apple-system, BlinkMacSystemFont, Inter, Segoe UI, sans-serif",
            size=12,
            color=COLORS["text"],
        ),
        title=title_cfg,
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=legend_y,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11.5, color=COLORS["muted"]),
        ),
        margin=m,
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor=COLORS["border_strong"],
            font=dict(color=COLORS["text"], size=12, family="-apple-system, BlinkMacSystemFont, Inter, sans-serif"),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor=COLORS["border"],
        tickfont=dict(color=COLORS["muted"], size=11.5),
        title_font=dict(color=COLORS["muted"], size=12),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=COLORS["grid"],
        zerolinecolor=COLORS["border"],
        linecolor="rgba(0,0,0,0)",
        tickfont=dict(color=COLORS["muted"], size=11.5),
        title_font=dict(color=COLORS["muted"], size=12),
    )
    return fig


_IT_MONTHS = {
    1: "Gen", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mag", 6: "Giu",
    7: "Lug", 8: "Ago", 9: "Set", 10: "Ott", 11: "Nov", 12: "Dic",
}


def _fmt_ym_it(ym: str) -> str:
    try:
        y, m = ym.split("-")
        return f"{_IT_MONTHS.get(int(m), m)} {y[2:]}"
    except Exception:
        return str(ym)


def _apply_italian_date_ticks(fig: go.Figure, date_series: pd.Series) -> None:
    dts = pd.to_datetime(date_series, errors="coerce").dropna().sort_values()
    if dts.empty:
        return
    span_days = int((dts.iloc[-1] - dts.iloc[0]).days)
    if span_days <= 120:
        ticks = pd.date_range(dts.iloc[0], dts.iloc[-1], freq="14D")
        labels = [f"{t.day} {_IT_MONTHS[t.month]}" for t in ticks]
    elif span_days <= 400:
        ticks = pd.date_range(dts.iloc[0].replace(day=1), dts.iloc[-1], freq="MS")
        labels = [f"{_IT_MONTHS[t.month]} {str(t.year)[2:]}" for t in ticks]
    else:
        ticks = pd.date_range(dts.iloc[0].replace(day=1), dts.iloc[-1], freq="2MS")
        labels = [f"{_IT_MONTHS[t.month]} {str(t.year)[2:]}" for t in ticks]
    fig.update_xaxes(tickvals=[t.strftime("%Y-%m-%d") for t in ticks], ticktext=labels)


def _empty_fig(msg: str, height: int = 280) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=13, color=COLORS["muted"]))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return apply_solariq_layout(fig, height=height, show_legend=False)


# ---------------------------------------------------------------------------
# Page 1 — Panoramica
# ---------------------------------------------------------------------------

def fig_production_timeline(cov_f: pd.DataFrame, show_srad: bool = False, height: int = 340) -> go.Figure:
    if cov_f.empty:
        return _empty_fig("Nessun dato disponibile nel periodo selezionato.", height)
    df = cov_f.sort_values("date").copy()

    if show_srad:
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["plant_e_mwh"],
                mode="lines",
                name="Energia prodotta (MWh)",
                line=dict(color=COLORS["green"], width=2.0),
                fill="tozeroy",
                fillcolor="rgba(47, 102, 75, 0.10)",
                hovertemplate="<b>%{x}</b><br>Energia: <b>%{y:.2f} MWh</b><extra></extra>",
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df["srad_mean_day"],
                mode="lines",
                name="Irraggiamento medio (W/m²)",
                line=dict(color=COLORS["gold"], width=1.6),
                hovertemplate="<b>%{x}</b><br>Irraggiamento medio: <b>%{y:.0f} W/m²</b><extra></extra>",
            ),
            secondary_y=True,
        )
        anom = df[df["state_today"] == 1.0]
        if not anom.empty:
            fig.add_trace(
                go.Scatter(
                    x=anom["date"],
                    y=anom["plant_e_mwh"],
                    mode="markers",
                    name="Evento termico Inverter5",
                    marker=dict(color=SEMANTIC["ANOMALY"], size=6.5, line=dict(color="#FFFFFF", width=1.0)),
                    hovertemplate="<b>%{x}</b><br>Energia: %{y:.2f} MWh<br>Evento termico Inverter5<extra></extra>",
                ),
                secondary_y=False,
            )
        fig.update_yaxes(title_text="MWh / giorno", secondary_y=False)
        fig.update_yaxes(title_text="W / m²", secondary_y=True, showgrid=False)
        _apply_italian_date_ticks(fig, df["date"])
        return apply_solariq_layout(fig, height=height, legend_y=1.04, margin=dict(l=54, r=54, t=44, b=42))

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["plant_e_mwh"],
            mode="lines",
            name="Energia giornaliera (MWh)",
            line=dict(color=COLORS["green"], width=2.1),
            fill="tozeroy",
            fillcolor="rgba(47, 102, 75, 0.11)",
            hovertemplate="<b>%{x}</b><br>Energia prodotta: <b>%{y:.2f} MWh</b><extra></extra>",
        )
    )
    anom = df[df["state_today"] == 1.0]
    if not anom.empty:
        fig.add_trace(
            go.Scatter(
                x=anom["date"],
                y=anom["plant_e_mwh"],
                mode="markers",
                name="Giornata con evento termico Inv5",
                marker=dict(color=SEMANTIC["ANOMALY"], size=6.5, line=dict(color="#FFFFFF", width=1.0)),
                hovertemplate="<b>%{x}</b><br>Energia: %{y:.2f} MWh<br>Evento termico su Inverter5<extra></extra>",
            )
        )
    fig.update_yaxes(title_text="MWh / giorno")
    fig.update_xaxes(title_text="")
    _apply_italian_date_ticks(fig, df["date"])
    return apply_solariq_layout(fig, height=height, legend_y=1.04, margin=dict(l=54, r=20, t=42, b=36))


def fig_inverter_yield_ranking(inv_f: pd.DataFrame, height: int = 330) -> go.Figure:
    sub = inv_f[inv_f["cov_100"] == True].copy()
    if sub.empty:
        return _empty_fig("Nessuna giornata completa disponibile.", height)
    agg = (
        sub.groupby("device", as_index=False)
        .agg(
            med_yield=("e_int_n_kwh_kwp", "median"),
            med_rel=("rel_yield", "median"),
            tot_mwh=("e_int_kwh", lambda s: float(s.sum()) / 1000.0),
        )
        .sort_values("med_yield", ascending=True)
    )
    fleet_med = float(agg["med_yield"].median())
    colors = [
        COLORS["blue"] if d == "Inverter5" else (COLORS["amber"] if d in ("Inverter1", "Inverter2") else COLORS["green_light"])
        for d in agg["device"]
    ]
    custom = np.stack([agg["med_rel"], agg["tot_mwh"]], axis=-1)
    fig = go.Figure(
        go.Bar(
            y=agg["device"],
            x=agg["med_yield"],
            orientation="h",
            marker=dict(color=colors, cornerradius=6),
            text=[f"{v:.2f}" for v in agg["med_yield"]],
            textposition="outside",
            textfont=dict(size=11.5, color=COLORS["text"]),
            customdata=custom,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Resa mediana: <b>%{x:.3f} kWh/kWp/g</b><br>"
                "Resa relativa vs flotta: %{customdata[0]:.4f}<br>"
                "Energia (giorni completi): %{customdata[1]:.1f} MWh<extra></extra>"
            ),
        )
    )
    fig.add_vline(x=fleet_med, line_dash="dash", line_color=COLORS["subtle"], line_width=1.2)
    fig.add_annotation(
        x=fleet_med, y=1.09, yref="paper",
        text=f"Mediana flotta: {fleet_med:.2f}".replace(".", ","),
        showarrow=False, font=dict(size=11, color=COLORS["muted"]), xanchor="center",
    )
    xmax = float(agg["med_yield"].max()) * 1.24 if len(agg) else 6.0
    fig.update_xaxes(range=[0, xmax], title="kWh / kWp al giorno")
    fig.update_yaxes(showgrid=False)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=84, r=42, t=46, b=42))


def fig_inverter_anomaly_comparison(inv_f: pd.DataFrame, height: int = 330) -> go.Figure:
    if inv_f.empty or "bit128_slots" not in inv_f.columns:
        return _empty_fig("Dati anomalie non disponibili.", height)
    agg = (
        inv_f.groupby("device", as_index=False)
        .agg(slots=("bit128_slots", "sum"), days=("bit128_slots", lambda s: int((s > 0).sum())))
        .sort_values(["slots", "device"], ascending=[True, False])
    )
    colors = [SEMANTIC["ANOMALY"] if d == "Inverter5" else "#C6CFC7" for d in agg["device"]]
    fig = go.Figure(
        go.Bar(
            y=agg["device"],
            x=agg["slots"],
            orientation="h",
            marker=dict(color=colors, cornerradius=6),
            text=[f"{int(s)} slot ({int(g)} g)" for s, g in zip(agg["slots"], agg["days"])],
            textposition="outside",
            textfont=dict(size=11, color=COLORS["text"]),
            customdata=agg["days"],
            hovertemplate="<b>%{y}</b><br>Record ERROR1 & 128: <b>%{x}</b><br>Giornate con evento: <b>%{customdata}</b><extra></extra>",
        )
    )
    xmax = max(float(agg["slots"].max()) * 1.44, 12.0)
    fig.update_xaxes(range=[0, xmax], title="Record ERROR1 & 128 (slot a 5 min)")
    fig.update_yaxes(showgrid=False)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=84, r=66, t=24, b=42))


def fig_device_monthly_yield(inv_all: pd.DataFrame, device: str, height: int = 230) -> go.Figure:
    sub = inv_all[(inv_all["device"] == device) & (inv_all["cov_100"] == True)].copy()
    if sub.empty:
        return _empty_fig("Dati mensili non disponibili.", height)
    sub["ym"] = sub["date"].str.slice(0, 7)
    agg = sub.groupby("ym", as_index=False)["rel_yield"].median()
    agg["ym_it"] = agg["ym"].map(_fmt_ym_it)
    fig = go.Figure(
        go.Scatter(
            x=agg["ym_it"], y=(agg["rel_yield"] - 1.0) * 100.0,
            mode="lines+markers",
            line=dict(color=COLORS["green"], width=2.2),
            marker=dict(size=6, color=COLORS["green"]),
            hovertemplate="<b>%{x}</b><br>Scarto vs mediana flotta: <b>%{y:+.2f}%</b><extra></extra>",
        )
    )
    fig.add_hline(y=0, line_dash="dash", line_color=COLORS["subtle"], line_width=1.1)
    fig.update_yaxes(title="Scarto vs flotta (%)")
    fig.update_xaxes(tickangle=-30)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=54, r=16, t=18, b=48))


# ---------------------------------------------------------------------------
# Page 2 — Anomalie
# ---------------------------------------------------------------------------

def fig_episodes_monthly(ep_f: pd.DataFrame, height: int = 300) -> go.Figure:
    if ep_f.empty:
        return _empty_fig("Nessun episodio rilevato nel periodo selezionato.", height)
    df = ep_f.copy()
    df["ym"] = df["day"].astype(str).str.slice(0, 7)
    agg = df.groupby("ym", as_index=False).agg(
        episodi=("minutes", "count"),
        nuovi=("new_2h", lambda s: int(s.astype(bool).sum())),
        giorni=("day", lambda s: s.astype(str).str.slice(0, 10).nunique()),
    )
    agg["ym_it"] = agg["ym"].map(_fmt_ym_it)
    fig = go.Figure(
        go.Bar(
            x=agg["ym_it"],
            y=agg["episodi"],
            marker=dict(color=COLORS["red"], cornerradius=6),
            text=agg["episodi"],
            textposition="outside",
            textfont=dict(size=11, color=COLORS["text"]),
            customdata=np.stack([agg["nuovi"], agg["giorni"]], axis=-1),
            hovertemplate=(
                "<b>%{x}</b><br>Episodi consecutivi: <b>%{y}</b><br>"
                "Nuove insorgenze (≥2h pulite): %{customdata[0]}<br>"
                "Giornate anomale distinte: %{customdata[1]}<extra></extra>"
            ),
        )
    )
    fig.update_yaxes(title="Episodi", range=[0, max(float(agg["episodi"].max()) * 1.22, 5)])
    fig.update_xaxes(tickangle=-25)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=48, r=16, t=22, b=52))


def fig_episodes_hourly(ep_f: pd.DataFrame, height: int = 280) -> go.Figure:
    if ep_f.empty:
        return _empty_fig("Nessun episodio nel periodo.", height)
    df = ep_f.copy()
    df["hour"] = df["start"].astype(str).str.slice(11, 13).astype(int)
    agg = df.groupby("hour", as_index=False).agg(
        tot=("minutes", "count"),
        nuovi=("new_2h", lambda s: int(s.astype(bool).sum())),
    )
    fig = go.Figure()
    fig.add_trace(go.Bar(x=agg["hour"], y=agg["tot"], name="Tutti gli episodi", marker=dict(color=COLORS["blue"], cornerradius=5)))
    fig.add_trace(go.Bar(x=agg["hour"], y=agg["nuovi"], name="Nuove insorgenze (≥2h)", marker=dict(color=COLORS["gold"], cornerradius=5)))
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title="Ora locale di inizio", dtick=1)
    fig.update_yaxes(title="Episodi")
    return apply_solariq_layout(fig, height=height, legend_y=1.06, margin=dict(l=48, r=16, t=42, b=42))


def fig_episodes_duration_hist(ep_f: pd.DataFrame, height: int = 270) -> go.Figure:
    if ep_f.empty:
        return _empty_fig("Nessun episodio nel periodo.", height)
    mins = pd.to_numeric(ep_f["minutes"], errors="coerce").dropna()
    med_m = float(mins.median())
    bins = [0, 5, 10, 15, 30, 60, 120, 10000]
    labels = ["5 min", "10 min", "15 min", "20–30 min", "35–60 min", "65–120 min", ">120 min"]
    counts = pd.cut(mins, bins=bins, labels=labels, right=True).value_counts().reindex(labels, fill_value=0)
    fig = go.Figure(
        go.Bar(
            x=list(counts.index),
            y=counts.to_numpy(int),
            marker=dict(color=COLORS["green"], cornerradius=6),
            text=[str(int(v)) for v in counts.to_numpy(int)],
            textposition="outside",
            textfont=dict(size=11, color=COLORS["text"]),
            hovertemplate="<b>Durata %{x}</b><br>Episodi: <b>%{y}</b><extra></extra>",
        )
    )
    fig.update_yaxes(title="Episodi", range=[0, max(float(counts.max()) * 1.24, 5)])
    fig.update_xaxes(title=f"Durata episodio consecutivo (mediana: {med_m:.0f} min)")
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=48, r=16, t=22, b=46))


def fig_anomaly_calendar(cov_daily: pd.DataFrame, year: int, height: int = 290) -> go.Figure:
    df = cov_daily.copy()
    df["dt"] = pd.to_datetime(df["date"])
    df = df[df["dt"].dt.year == year].copy()
    if df.empty:
        return _empty_fig(f"Nessuna giornata disponibile per il {year}.", height)
    months = sorted(df["dt"].dt.month.unique())
    m_names = {1: "Gen", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mag", 6: "Giu", 7: "Lug", 8: "Ago", 9: "Set", 10: "Ott", 11: "Nov", 12: "Dic"}

    z = np.full((len(months), 31), np.nan)
    hover = [["" for _ in range(31)] for _ in range(len(months))]
    for ri, m in enumerate(months):
        sub = df[df["dt"].dt.month == m]
        for _, r in sub.iterrows():
            ci = int(r["dt"].day) - 1
            if bool(r["excluded_day"]):
                z[ri, ci] = 0.0
                st_lbl = f"Esclusa (copertura {r['inv5_cov']*100:.1f}%, {int(r['missing_light_slots'])} slot luce mancanti)"
            elif r["state_today"] == 1.0:
                z[ri, ci] = 2.0
                st_lbl = f"Anomalia bit 128 ({int(r['n_bit128_slots'])} record a 5 min)"
            else:
                z[ri, ci] = 1.0
                st_lbl = "Normale (copertura 100%, 0 record bit 128)"
            e_str = f"{r['plant_e_mwh']:.2f} MWh" if pd.notna(r["plant_e_mwh"]) else "N/D"
            t_str = f"{r['t5_max_c']:.1f} °C" if pd.notna(r["t5_max_c"]) else "N/D"
            hover[ri][ci] = f"<b>{r['date']}</b><br>Stato: {st_lbl}<br>Energia impianto: {e_str}<br>T_WR1 max Inv5: {t_str}"

    # Luminous light-theme semantic calendar: Stone grey (Excluded), Soft sage (Normal), Coral red (Anomaly)
    colorscale = [
        [0.00, "#C7CCC5"], [0.33, "#C7CCC5"],
        [0.34, "#CFE3D3"], [0.66, "#CFE3D3"],
        [0.67, "#D1494E"], [1.00, "#D1494E"],
    ]
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=list(range(1, 32)),
            y=[m_names[m] for m in months],
            colorscale=colorscale,
            zmin=0, zmax=2,
            xgap=4, ygap=4,
            text=hover,
            hovertemplate="%{text}<extra></extra>",
            showscale=False,
        )
    )
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(dtick=2, showgrid=False, title="Giorno del mese")
    return apply_solariq_layout(fig, height=height, title=f"Anno {year}", show_legend=False, margin=dict(l=44, r=12, t=38, b=40))


def fig_physical_conditions_compare(merged_f: pd.DataFrame, height: int = 410) -> go.Figure:
    df = merged_f[merged_f["state_today"].isin([0.0, 1.0])].copy()
    if df.empty or df["state_today"].nunique() < 2:
        return _empty_fig("Servono sia giornate normali sia giornate anomale nel periodo selezionato.", height)

    panels = [
        ("t5_max_c", "Temperatura max Inv5 (°C)"),
        ("p5_max_kw", "Potenza max Inv5 (kW)"),
        ("i5_max_a", "Corrente max Inv5 (A)"),
        ("srad_mean_day", "Irraggiamento medio (W/m²)"),
        ("sd6_max_ewma3", "Variabilità corrente (A)"),
        ("M_peak", "Indice empirico M_peak (A eq.)"),
    ]
    fig = make_subplots(rows=2, cols=3, horizontal_spacing=0.09, vertical_spacing=0.20, subplot_titles=[p[1] for p in panels])
    norm = df[df["state_today"] == 0.0]
    anom = df[df["state_today"] == 1.0]
    for idx, (col, _) in enumerate(panels):
        r, c = idx // 3 + 1, idx % 3 + 1
        fig.add_trace(go.Box(y=norm[col].dropna(), name="Normali", marker_color=COLORS["green"], boxmean=True, showlegend=(idx == 0), legendgroup="n"), row=r, col=c)
        fig.add_trace(go.Box(y=anom[col].dropna(), name="Anomale (bit 128)", marker_color=COLORS["red"], boxmean=True, showlegend=(idx == 0), legendgroup="a"), row=r, col=c)
    for ann in fig.layout.annotations:
        ann.font.size = 11.5
        ann.font.color = COLORS["text"]
    return apply_solariq_layout(fig, height=height, legend_y=1.08, margin=dict(l=44, r=16, t=64, b=28))


def fig_summer_25_vs_26_rates(cov_daily: pd.DataFrame, height: int = 270) -> go.Figure:
    rows = []
    for lbl, start, end in [("Estate 2025", "2025-06-01", "2025-08-31"), ("Estate 2026", "2026-06-01", "2026-08-31")]:
        sub = cov_daily[(cov_daily["date"] >= start) & (cov_daily["date"] <= end) & (~cov_daily["excluded_day"])].sort_values("date")
        prev = float((sub["state_today"] == 1.0).mean()) * 100.0 if len(sub) else 0.0
        st_s = sub["state_today"].to_numpy(float)
        dt_s = pd.to_datetime(sub["date"]).diff().dt.days.to_numpy(float)
        prev_pos = np.r_[False, (st_s[:-1] == 1.0) & (dt_s[1:] == 1.0)]
        rec_rate = float(np.mean(st_s[prev_pos] == 1.0) * 100.0) if prev_pos.any() else 0.0
        rows.append({"Periodo": lbl, "Giornate anomale (%)": prev, "Ripetizione giorno successivo (%)": rec_rate})
    rdf = pd.DataFrame(rows)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=rdf["Periodo"], y=rdf["Giornate anomale (%)"], name="Giornate anomale (%)", marker=dict(color=COLORS["blue"], cornerradius=6), text=[f"{v:.1f}%" for v in rdf["Giornate anomale (%)"]], textposition="outside"))
    fig.add_trace(go.Bar(x=rdf["Periodo"], y=rdf["Ripetizione giorno successivo (%)"], name="Ripetizione al giorno dopo (%)", marker=dict(color=COLORS["gold"], cornerradius=6), text=[f"{v:.1f}%" for v in rdf["Ripetizione giorno successivo (%)"]], textposition="outside"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Percentuale (%)", range=[0, 92])
    return apply_solariq_layout(fig, height=height, legend_y=1.06, margin=dict(l=48, r=16, t=46, b=36))


def fig_intraday_5min(
    intra_df: pd.DataFrame,
    day_str: str,
    title_prefix: str,
    show_anomalies: bool = False,
    height: int = 380,
) -> go.Figure:
    sub = intra_df[intra_df["day"] == day_str].copy()
    if sub.empty:
        return _empty_fig(f"Telemetria a 5 minuti non disponibile per il {day_str}.", height)

    sub["hhmm"] = sub["ts"].str.slice(11, 16)
    sub = sub[(sub["hhmm"] >= "05:00") & (sub["hhmm"] <= "21:30")]

    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.13,
        subplot_titles=(f"{title_prefix} ({day_str}) · Potenza AC (kW) e Irraggiamento (W/m²)", "Temperatura T_WR1 (°C) e Corrente AC max Inverter5 (A)"),
        specs=[[{"secondary_y": True}], [{"secondary_y": True}]],
    )
    fig.add_trace(go.Scatter(x=sub["hhmm"], y=sub["p5_kw"], name="Potenza Inv5 (kW)", line=dict(color=COLORS["green"], width=2.1)), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=sub["hhmm"], y=sub["peer_kw_scaled"], name="Stima pari scalata (kW)", line=dict(color=COLORS["blue"], width=1.5, dash="dot")), row=1, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=sub["hhmm"], y=sub["srad"], name="Irraggiamento (W/m²)", line=dict(color="rgba(229, 181, 54, 0.85)", width=1.3), fill="tozeroy", fillcolor="rgba(229, 181, 54, 0.12)"), row=1, col=1, secondary_y=True)

    fig.add_trace(go.Scatter(x=sub["hhmm"], y=sub["t5_c"], name="T_WR1 Inv5 (°C)", line=dict(color=COLORS["red"], width=2.1)), row=2, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=sub["hhmm"], y=sub["t_peer_c"], name="T_WR1 Pari (°C)", line=dict(color=COLORS["slate"], width=1.5, dash="dot")), row=2, col=1, secondary_y=False)
    fig.add_trace(go.Scatter(x=sub["hhmm"], y=sub["i5_a"], name="Corrente max Inv5 (A)", line=dict(color=COLORS["blue"], width=1.5)), row=2, col=1, secondary_y=True)

    if show_anomalies:
        anom = sub[sub["flag128"] == 1]
        if not anom.empty:
            fig.add_trace(
                go.Scatter(
                    x=anom["hhmm"], y=anom["t5_c"], mode="markers",
                    name="Slot ERROR1 & 128",
                    marker=dict(color=COLORS["red"], size=8.5, line=dict(color="#FFFFFF", width=1.2)),
                ),
                row=2, col=1, secondary_y=False,
            )

    fig.update_yaxes(title_text="kW", row=1, col=1, secondary_y=False)
    fig.update_yaxes(title_text="W/m²", row=1, col=1, secondary_y=True, showgrid=False)
    fig.update_yaxes(title_text="°C", row=2, col=1, secondary_y=False)
    fig.update_yaxes(title_text="A", row=2, col=1, secondary_y=True, showgrid=False)
    fig.update_xaxes(nticks=10, row=2, col=1, title_text="Ora locale (Europe/Rome)")
    for ann in fig.layout.annotations:
        ann.font.size = 12
        ann.font.color = COLORS["text"]
    return apply_solariq_layout(fig, height=height + 24, legend_y=1.10, margin=dict(l=52, r=52, t=82, b=42))


# ---------------------------------------------------------------------------
# Page 3 — Previsioni
# ---------------------------------------------------------------------------

def fig_risk_arc(prob_raw: float, threshold: float, height: int = 195) -> go.Figure:
    """Minimal Solarix-inspired semi-circular risk indicator for a single percentage."""
    val = float(np.clip(prob_raw * 100.0, 0.0, 100.0))
    th_pct = float(threshold * 100.0)
    bar_col = COLORS["red"] if prob_raw >= threshold else (COLORS["amber"] if prob_raw >= threshold - 0.10 else COLORS["green"])

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=val,
            number=dict(
                suffix="%",
                valueformat=".1f",
                font=dict(size=38, color=COLORS["text"], family="-apple-system, BlinkMacSystemFont, Inter, sans-serif"),
            ),
            gauge=dict(
                shape="angular",
                axis=dict(
                    range=[0, 100],
                    tickvals=[0, round(th_pct), 100],
                    ticktext=["0%", f"Soglia {th_pct:.0f}%", "100%"],
                    tickfont=dict(size=10.5, color=COLORS["muted"]),
                    tickcolor=COLORS["border"],
                ),
                bar=dict(color=bar_col, thickness=0.26),
                bgcolor=COLORS["surface_soft"],
                borderwidth=0,
                threshold=dict(line=dict(color=COLORS["text"], width=2.4), thickness=0.72, value=th_pct),
            ),
        )
    )
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=28, r=28, t=18, b=6))


def fig_logit_contributions(row: pd.Series, b0: float, feature_vals: dict[str, float], height: int = 430) -> go.Figure:
    c_cols = [c for c in row.index if c.startswith("contrib_")]
    items = []
    for col in c_cols:
        fname = col.replace("contrib_", "")
        val = float(row[col])
        meta = FEATURE_INFO.get(fname, {"short": fname, "unit": "", "explain": ""})
        raw_v = feature_vals.get(fname, np.nan)
        v_str = f"{raw_v:.3g} {meta['unit']}".strip() if pd.notna(raw_v) else "imputato su mediana 2025"
        items.append({"feature": fname, "label": meta["short"], "contrib": val, "abs_c": abs(val), "raw_val": v_str, "explain": meta["explain"]})
    df_c = pd.DataFrame(items).sort_values("abs_c", ascending=True)
    colors = [COLORS["red"] if v >= 0 else COLORS["green"] for v in df_c["contrib"]]
    custom = np.stack([df_c["feature"], df_c["raw_val"], df_c["explain"]], axis=-1)

    fig = go.Figure(
        go.Bar(
            y=df_c["label"],
            x=df_c["contrib"],
            orientation="h",
            marker=dict(color=colors, cornerradius=5),
            text=[f"{v:+.2f}" for v in df_c["contrib"]],
            textposition="outside",
            textfont=dict(size=11, color=COLORS["text"]),
            customdata=custom,
            hovertemplate=(
                "<b>%{y}</b> (<code>%{customdata[0]}</code>)<br>"
                "Contributo al log-odds: <b>%{x:+.3f}</b><br>"
                "Valore giorno t: %{customdata[1]}<br>"
                "<i>%{customdata[2]}</i><extra></extra>"
            ),
        )
    )
    fig.add_vline(x=0, line_color=COLORS["subtle"], line_width=1.1)
    max_abs = max(float(df_c["abs_c"].max()), 0.35)
    fig.update_xaxes(range=[-max_abs * 1.32, max_abs * 1.32], title=f"Contributo al log-odds (intercetta base b₀ = {b0:+.2f})")
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11))
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=260, r=42, t=22, b=46))


def fig_risk_timeline(df_pred: pd.DataFrame, policy: dict, height: int = 350) -> go.Figure:
    d = df_pred.copy()
    d["alarm"] = get_policy_alarm(d, policy)
    d["outcome"] = [classify_outcome(int(yt), int(al)) for yt, al in zip(d["y_true"], d["alarm"])]
    th = float(policy["threshold"])

    fig = go.Figure()
    fig.add_hrect(y0=th, y1=1.02, fillcolor="rgba(217, 119, 6, 0.06)", line_width=0)
    fig.add_trace(
        go.Scatter(
            x=d["target_date"], y=d["prob_raw"], mode="lines", name="Probabilità stimata (grezza)",
            line=dict(color=COLORS["blue"], width=2.1),
            hovertemplate="<b>Target: %{x}</b><br>Probabilità grezza: %{y:.1%}<extra></extra>",
        )
    )
    fig.add_hline(
        y=th, line_dash="dash", line_color=COLORS["amber"], line_width=1.3,
        annotation_text=f"Soglia 2025 ({th:.3f})", annotation_position="top right",
        annotation_font=dict(color=COLORS["amber_text"], size=11),
    )
    for code, lbl, col, sym, sz in [
        ("TP", "Anomalia anticipata", SEMANTIC["TP"], "circle", 8.5),
        ("FP", "Falso allarme", SEMANTIC["FP"], "diamond", 8.0),
        ("FN", "Anomalia mancata", SEMANTIC["FN"], "x", 9.5),
    ]:
        sub = d[d["outcome"] == code]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub["target_date"], y=sub["prob_raw"], mode="markers", name=f"{lbl} ({len(sub)})",
                marker=dict(color=col, size=sz, symbol=sym, line=dict(color="#FFFFFF", width=1.1)),
                customdata=sub["issue_date"],
                hovertemplate=f"<b>{lbl}</b><br>Target: %{{x}} (emessa %{{customdata}} 23:55)<br>Probabilità: %{{y:.1%}}<extra></extra>",
            )
        )
    fig.update_yaxes(range=[-0.02, 1.03], tickformat=".0%", title="Probabilità stimata")
    fig.update_xaxes(title="Giornata prevista (t+1)")
    return apply_solariq_layout(fig, height=height, legend_y=1.06, margin=dict(l=52, r=18, t=48, b=42))


# ---------------------------------------------------------------------------
# Page 4 — Prestazioni
# ---------------------------------------------------------------------------

def fig_confusion_matrix_human(tp: int, fp: int, fn: int, tn: int, height: int = 310) -> go.Figure:
    """Clean luminous 2×2 confusion matrix immediately understandable without jargon."""
    tot = max(tp + fp + fn + tn, 1)
    x_cats = ["Nessun allarme", "Allarme preventivo"]
    y_cats = ["Normale<br>(osservata)", "Anomalia<br>(osservata)"]
    cells = [
        [
            (f"<b>{tn}</b><br>Normali ({tn/tot:.0%})", "#1C221E"),
            (f"<b>{fp}</b><br>Falsi allarmi ({fp/tot:.0%})", "#8A4505"),
        ],
        [
            (f"<b>{fn}</b><br>Mancate ({fn/tot:.0%})", "#9B2429"),
            (f"<b>{tp}</b><br>Individuate ({tp/tot:.0%})", "#1D4D35"),
        ],
    ]
    fig = go.Figure(
        go.Heatmap(
            z=[[0.12, 0.62], [0.92, 0.36]],
            x=x_cats,
            y=y_cats,
            colorscale=[
                [0.00, "#EFF2EC"], [0.24, "#EFF2EC"],
                [0.25, "#DCECE1"], [0.49, "#DCECE1"],
                [0.50, "#FDF0D5"], [0.74, "#FDF0D5"],
                [0.75, "#FCE6E6"], [1.00, "#FCE6E6"],
            ],
            zmin=0, zmax=1,
            showscale=False,
            xgap=8, ygap=8,
            hoverinfo="skip",
        )
    )
    for ri in range(2):
        for ci in range(2):
            txt, col = cells[ri][ci]
            fig.add_annotation(
                x=x_cats[ci], y=y_cats[ri], text=txt, showarrow=False,
                font=dict(size=14, color=col, family="-apple-system, BlinkMacSystemFont, Inter, sans-serif"),
            )
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=92, r=14, t=18, b=42))


def fig_operational_benchmarks(bench_df: pd.DataFrame, height: int = 310) -> go.Figure:
    """Clean horizontal bar chart comparing ONLY operational models (no future oracles)."""
    op = bench_df[~bench_df["Categoria"].str.contains("Oracolo", case=False, na=False)].sort_values("Est26_AP", ascending=True).copy()
    name_map = {
        "Baseline 2 — Temperatura (T_WR1 max oggi)": "Baseline temperatura (T_WR1)",
        "Baseline 1 — Persistenza (Today_state)": "Baseline persistenza",
        "Baseline 3 — Compatta fisica (in-fold α_T)": "Baseline fisica compatta",
        "Traccia — Random Forest 14f (reg. d=4, leaf=5)": "Random Forest (14 variabili)",
        "M_FINAL_14f (Logistica L2, 14f)": "Regressione logistica L2",
    }
    op["Label"] = op["Modello"].map(lambda s: name_map.get(s, s))
    colors = [
        COLORS["green"] if "Finale" in c else (COLORS["blue"] if "Classificatore" in c else "#BCC5BE")
        for c in op["Categoria"]
    ]
    custom = np.stack([op["Est26_AUC"], op["WF25_Score"]], axis=-1)
    fig = go.Figure(
        go.Bar(
            y=op["Label"],
            x=op["Est26_AP"],
            orientation="h",
            marker=dict(color=colors, cornerradius=6),
            text=[f"{v:.3f}" for v in op["Est26_AP"]],
            textposition="outside",
            textfont=dict(size=11.5, color=COLORS["text"]),
            customdata=custom,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Average Precision (Estate 2026): <b>%{x:.4f}</b><br>"
                "ROC-AUC (Estate 2026): %{customdata[0]:.4f}<br>"
                "WF Score (Estate 2025): %{customdata[1]:.4f}<extra></extra>"
            ),
        )
    )
    fig.update_xaxes(range=[0, 0.86], title="Average Precision (Estate 2026)")
    fig.update_yaxes(showgrid=False)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=200, r=42, t=18, b=42))


def fig_oracles_comparison(bench_df: pd.DataFrame, height: int = 270) -> go.Figure:
    sub = bench_df[bench_df["Categoria"].str.contains("Oracolo|Finale", case=False, na=False)].sort_values("Est26_AP", ascending=True)
    colors = [COLORS["green"] if "Finale" in c else COLORS["gold"] for c in sub["Categoria"]]
    fig = go.Figure(
        go.Bar(
            y=sub["Modello"], x=sub["Est26_AP"], orientation="h",
            marker=dict(color=colors, cornerradius=6),
            text=[f"{v:.3f}" for v in sub["Est26_AP"]], textposition="outside",
            hovertemplate="<b>%{y}</b><br>AP Estate 2026: <b>%{x:.4f}</b><extra></extra>",
        )
    )
    fig.update_xaxes(range=[0, 1.08], title="Average Precision (Estate 2026)")
    fig.update_yaxes(showgrid=False)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=275, r=42, t=18, b=42))


def fig_family_importance(fi_df: pd.DataFrame, height: int = 250) -> go.Figure:
    df = fi_df.copy()
    df["abs_beta"] = df["Beta_Full"].abs()
    agg = df.groupby("Canale_Fisico", as_index=False).agg(peso=("abs_beta", "sum"), n_var=("Feature", "count"))
    tot = float(agg["peso"].sum()) or 1.0
    agg["quota"] = agg["peso"] / tot * 100.0
    agg["label"] = [CHANNEL_META.get(k, {"label": k})["label"] for k in agg["Canale_Fisico"]]
    agg["color"] = [CHANNEL_META.get(k, {"color": COLORS["green"]})["color"] for k in agg["Canale_Fisico"]]
    agg["desc"] = [CHANNEL_META.get(k, {"desc": ""})["desc"] for k in agg["Canale_Fisico"]]
    agg = agg.sort_values("quota", ascending=True)
    fig = go.Figure(
        go.Bar(
            y=agg["label"], x=agg["quota"], orientation="h",
            marker=dict(color=agg["color"], cornerradius=6),
            text=[f"{q:.1f}% ({int(n)} var.)" for q, n in zip(agg["quota"], agg["n_var"])],
            textposition="outside",
            textfont=dict(size=11.5, color=COLORS["text"]),
            customdata=np.stack([agg["peso"], agg["desc"]], axis=-1),
            hovertemplate="<b>%{y}</b><br>Peso relativo |β|: <b>%{x:.1f}%</b><br><i>%{customdata[1]}</i><extra></extra>",
        )
    )
    fig.update_xaxes(range=[0, max(float(agg["quota"].max()) * 1.35, 42)], title="Peso relativo sui coefficienti standardizzati (%)")
    fig.update_yaxes(showgrid=False)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=235, r=46, t=18, b=42))


def fig_feature_importance(fi_df: pd.DataFrame, height: int = 440) -> go.Figure:
    df = fi_df.iloc[::-1].copy()
    df["label"] = [FEATURE_INFO.get(f, {"short": f})["short"] for f in df["Feature"]]
    fig = go.Figure()
    for ch_key, meta in CHANNEL_META.items():
        sub = df[df["Canale_Fisico"] == ch_key]
        if sub.empty:
            continue
        fig.add_trace(
            go.Bar(
                y=sub["label"], x=sub["Beta_Full"], orientation="h", name=meta["short"],
                marker=dict(color=meta["color"], cornerradius=5),
                error_x=dict(type="data", array=sub["Fold_SD"], color=COLORS["subtle"], thickness=1.2, width=3),
                text=[f"{b:+.2f} ({int(round(s*5))}/5)" for b, s in zip(sub["Beta_Full"], sub["Sign_Agreement"])],
                textposition="outside", textfont=dict(size=10.5, color=COLORS["text"]),
                customdata=np.stack([sub["Feature"], sub["Fold_SD"], sub["Sign_Agreement"]], axis=-1),
                hovertemplate="<b>%{y}</b> (<code>%{customdata[0]}</code>)<br>β (Est25): <b>%{x:+.3f}</b> ± %{customdata[1]:.3f}<br>Stabilità segno: %{customdata[2]:.0%}<extra></extra>",
            )
        )
    fig.add_vline(x=0, line_color=COLORS["subtle"], line_width=1.1)
    fig.update_layout(barmode="overlay")
    fig.update_yaxes(categoryorder="array", categoryarray=list(df["label"]), showgrid=False)
    fig.update_xaxes(range=[-0.58, 0.58], title="Coefficiente standardizzato β (Estate 2025) ± SD tra fold")
    return apply_solariq_layout(fig, height=height, legend_y=1.05, margin=dict(l=260, r=42, t=54, b=44))


def fig_roc_pr_curves(oof_df: pd.DataFrame, test_df: pd.DataFrame, policies: dict, height: int = 340) -> go.Figure:
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.11, subplot_titles=("Curva ROC", "Curva Precision-Recall (passo-passo)"))
    fpr_v, tpr_v, _ = roc_curve_points(oof_df["y_true"], oof_df["prob_raw"])
    pr_v, rc_v, _ = pr_curve_points(oof_df["y_true"], oof_df["prob_raw"])
    fpr_t, tpr_t, _ = roc_curve_points(test_df["y_true"], test_df["prob_raw"])
    pr_t, rc_t, _ = pr_curve_points(test_df["y_true"], test_df["prob_raw"])

    fig.add_trace(go.Scatter(x=fpr_v, y=tpr_v, name="Validation WF 2025", line=dict(color=COLORS["blue"], width=2.0, dash="dash")), row=1, col=1)
    fig.add_trace(go.Scatter(x=fpr_t, y=tpr_t, name="Test Estate 2026", line=dict(color=COLORS["green"], width=2.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], line=dict(color=COLORS["border_strong"], width=1.1, dash="dot"), showlegend=False), row=1, col=1)

    fig.add_trace(go.Scatter(x=rc_v, y=pr_v, line=dict(color=COLORS["blue"], width=2.0, dash="dash"), line_shape="hv", showlegend=False), row=1, col=2)
    fig.add_trace(go.Scatter(x=rc_t, y=pr_t, line=dict(color=COLORS["green"], width=2.5), line_shape="hv", showlegend=False), row=1, col=2)
    prev_t = float(test_df["y_true"].mean())
    fig.add_hline(y=prev_t, line_dash="dot", line_color=COLORS["subtle"], row=1, col=2, annotation_text=f"Prevalenza ({prev_t:.1%})", annotation_position="bottom left", annotation_font=dict(size=10, color=COLORS["muted"]))

    for pid, col, sym in [("oof_yj", COLORS["red"], "diamond"), ("raw50", COLORS["amber"], "circle")]:
        pol = policies[pid]
        al = get_policy_alarm(test_df, pol)
        yt = test_df["y_true"].to_numpy(int)
        tp = int(((yt == 1) & (al == 1)).sum())
        fp = int(((yt == 0) & (al == 1)).sum())
        fn = int(((yt == 1) & (al == 0)).sum())
        tn = int(((yt == 0) & (al == 0)).sum())
        fig.add_trace(go.Scatter(x=[fp / max(fp + tn, 1)], y=[tp / max(tp + fn, 1)], mode="markers", name=pol["short"], marker=dict(color=col, size=9.5, symbol=sym, line=dict(color="#FFFFFF", width=1.3))), row=1, col=1)
        fig.add_trace(go.Scatter(x=[tp / max(tp + fn, 1)], y=[tp / max(tp + fp, 1)], mode="markers", marker=dict(color=col, size=9.5, symbol=sym, line=dict(color="#FFFFFF", width=1.3)), showlegend=False), row=1, col=2)

    fig.update_xaxes(title_text="Tasso falsi positivi (FPR)", range=[-0.02, 1.02], row=1, col=1)
    fig.update_yaxes(title_text="Recall", range=[-0.02, 1.02], row=1, col=1)
    fig.update_xaxes(title_text="Recall", range=[-0.02, 1.02], row=1, col=2)
    fig.update_yaxes(title_text="Precision", range=[-0.02, 1.04], row=1, col=2)
    for ann in fig.layout.annotations:
        if ann.y > 0.9:
            ann.font.size = 12.5
            ann.font.color = COLORS["text"]
    return apply_solariq_layout(fig, height=height, legend_y=1.10, margin=dict(l=48, r=20, t=68, b=42))


def fig_calibration_curve(test_df: pd.DataFrame, height: int = 290) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Ideale", line=dict(color=COLORS["border_strong"], dash="dot", width=1.3)))
    bins = np.linspace(0.0, 1.0, 6)
    for col, lbl, color in [("prob_raw", "Probabilità grezze", COLORS["blue"]), ("prob_platt25", "Calibrate (Platt25)", COLORS["green"])]:
        sub = test_df[[col, "y_true"]].dropna().copy()
        sub["bin"] = pd.cut(sub[col], bins=bins, include_lowest=True)
        agg = sub.groupby("bin", observed=True).agg(p_mean=(col, "mean"), y_rate=("y_true", "mean"), n=("y_true", "count")).reset_index()
        fig.add_trace(go.Scatter(x=agg["p_mean"], y=agg["y_rate"], mode="lines+markers", name=lbl, line=dict(color=color, width=2.2), marker=dict(size=7.5), customdata=agg["n"], hovertemplate=f"<b>{lbl}</b><br>Prob. media: %{{x:.1%}}<br>Frequenza osservata: %{{y:.1%}} (n=%{{customdata}})<extra></extra>"))
    fig.update_xaxes(title="Probabilità stimata media", range=[-0.02, 1.02], tickformat=".0%")
    fig.update_yaxes(title="Frequenza osservata", range=[-0.02, 1.02], tickformat=".0%")
    return apply_solariq_layout(fig, height=height, legend_y=1.06, margin=dict(l=52, r=18, t=46, b=42))


def fig_bootstrap_forest(boot_df: pd.DataFrame, height: int = 285) -> go.Figure:
    df = boot_df.iloc[::-1].copy()
    lo_list, hi_list = [], []
    for ci_str in df["dAP_CI95"]:
        parts = ci_str.strip("[]").split(",")
        lo_list.append(float(parts[0]))
        hi_list.append(float(parts[1]))
    d_ap = df["dAP"].to_numpy(float)
    cols = [COLORS["green"] if lo > 0 else COLORS["amber"] for lo in lo_list]
    fig = go.Figure(
        go.Scatter(
            x=d_ap, y=df["Confronto (M_FINAL_14f vs ...)"], mode="markers+text",
            error_x=dict(type="data", symmetric=False, array=np.array(hi_list) - d_ap, arrayminus=d_ap - np.array(lo_list), color=COLORS["subtle"], thickness=1.7, width=5),
            marker=dict(color=cols, size=9.5, line=dict(color="#FFFFFF", width=1.2)),
            text=[f"{v:+.3f} ({p*100:.0f}%)" for v, p in zip(d_ap, df["P_dAP>0"])],
            textposition="top center", textfont=dict(size=10.5, color=COLORS["text"]),
            customdata=np.stack([df["dAP_CI95"], df["P_dAP>0"]], axis=-1),
            hovertemplate="<b>Logistica L2 vs %{y}</b><br>ΔAP: %{x:+.4f}<br>IC 95%: %{customdata[0]}<br>P(ΔAP > 0): %{customdata[1]:.1%}<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_dash="dash", line_color=COLORS["red"], line_width=1.2)
    fig.update_xaxes(title="Δ Average Precision (IC 95% Bootstrap 7 giorni)")
    fig.update_yaxes(showgrid=False)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=245, r=28, t=22, b=44))


# ---------------------------------------------------------------------------
# Page 5 — Qualità dei dati
# ---------------------------------------------------------------------------

def fig_ex1_discrepancies(ex1_disc: pd.DataFrame, height: int = 300) -> go.Figure:
    fig = go.Figure()
    for grp, col in [("Copertura 100%", COLORS["green"]), ("Copertura <100%", COLORS["amber"])]:
        sub = ex1_disc[ex1_disc["Gruppo"] == grp]
        fig.add_trace(
            go.Bar(
                x=sub["Fascia_scarto"], y=sub["Quota"] * 100.0, name=grp,
                marker=dict(color=col, cornerradius=5),
                text=[f"{q*100:.1f}%" if q > 0.005 else "" for q in sub["Quota"]],
                textposition="outside",
                customdata=sub["Conteggio"],
                hovertemplate=f"<b>{grp} · %{{x}}</b><br>Quota: <b>%{{y:.1f}}%</b> (%{{customdata}} giorni-inverter)<extra></extra>",
            )
        )
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Quota (%)", range=[0, 92])
    fig.update_xaxes(title="Scarto assoluto |E_INT − ΔE_TOTAL|")
    return apply_solariq_layout(fig, height=height, legend_y=1.06, margin=dict(l=48, r=16, t=46, b=44))


def fig_ex2_gap_categories(ex2_gaps: pd.DataFrame, height: int = 270) -> go.Figure:
    agg = ex2_gaps.groupby("Class", as_index=False).agg(
        intervalli=("Minutes", "count"),
        ore_tot=("Minutes", lambda s: float(s.sum()) / 60.0),
    ).sort_values("intervalli", ascending=True)
    col_map = {
        "Probabile perdita comunicazione (inverter attivo)": COLORS["amber"],
        "Possibile fermo / mancanza produzione": COLORS["red"],
        "Indeterminato": COLORS["slate"],
    }
    short_map = {
        "Probabile perdita comunicazione (inverter attivo)": "Probabile perdita<br>comunicazione",
        "Possibile fermo / mancanza produzione": "Possibile fermo /<br>mancata produzione",
        "Indeterminato": "Indeterminato",
    }
    fig = go.Figure(
        go.Bar(
            y=[short_map.get(c, c) for c in agg["Class"]],
            x=agg["intervalli"],
            orientation="h",
            marker=dict(color=[col_map.get(c, COLORS["blue"]) for c in agg["Class"]], cornerradius=6),
            text=[f"{int(n)} ({h:.0f} h)" for n, h in zip(agg["intervalli"], agg["ore_tot"])],
            textposition="outside", textfont=dict(size=11, color=COLORS["text"]),
            customdata=agg["Class"],
            hovertemplate="<b>%{customdata}</b><br>Intervalli mancanti: <b>%{x}</b><extra></extra>",
        )
    )
    fig.update_xaxes(range=[0, max(float(agg["intervalli"].max()) * 1.46, 12)], title="Intervalli mancanti (10 inverter)")
    fig.update_yaxes(showgrid=False)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=155, r=66, t=20, b=42))


def fig_pyranometer_availability(cov_daily: pd.DataFrame, height: int = 290) -> go.Figure:
    df = cov_daily.copy()
    df["ym"] = df["date"].str.slice(0, 7)
    agg = df.groupby("ym", as_index=False).agg(p1=("p1_day_cov", "mean"), p2=("p2_day_cov", "mean"), fused=("rad_day_cov", "mean"))
    agg["ym_it"] = agg["ym"].map(_fmt_ym_it)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=agg["ym_it"], y=agg["p1"] * 100, mode="lines+markers", name="Piranometro 1", line=dict(color=COLORS["gold"], width=2.0)))
    fig.add_trace(go.Scatter(x=agg["ym_it"], y=agg["p2"] * 100, mode="lines+markers", name="Piranometro 2", line=dict(color=COLORS["green"], width=2.2)))
    fig.add_trace(go.Scatter(x=agg["ym_it"], y=agg["fused"] * 100, mode="lines", name="Serie fusa (P1/P2)", line=dict(color=COLORS["blue"], width=1.6, dash="dot")))
    fig.update_yaxes(title="Disponibilità (%)", range=[0, 108])
    fig.update_xaxes(tickangle=-30)
    return apply_solariq_layout(fig, height=height, legend_y=1.06, margin=dict(l=48, r=16, t=46, b=52))


def fig_yield_heatmap(inv_daily: pd.DataFrame, height: int = 335) -> go.Figure:
    df = inv_daily[inv_daily["cov_100"] == True].copy()
    if df.empty:
        return _empty_fig("Nessuna giornata completa disponibile.", height)
    df["ym"] = df["date"].str.slice(0, 7)
    piv = df.pivot_table(index="device", columns="ym", values="rel_yield", aggfunc="median")
    piv = piv.reindex(sorted(piv.index, key=lambda s: int(s.replace("Inverter", ""))))
    fig = go.Figure(
        go.Heatmap(
            z=piv.to_numpy(float),
            x=[_fmt_ym_it(c) for c in piv.columns],
            y=list(piv.index),
            colorscale=[
                [0.0, "#D1494E"],
                [0.32, "#F3C54B"],
                [0.50, "#F3F5F0"],
                [0.68, "#7CB594"],
                [1.0, "#2F664B"],
            ],
            zmin=0.95, zmax=1.05,
            xgap=2, ygap=2,
            colorbar=dict(title="Resa rel.", thickness=12, tickformat=".2f"),
            hovertemplate="<b>%{y}</b> · %{x}<br>Resa relativa vs mediana flotta: <b>%{z:.4f}</b><extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False, tickangle=-35)
    return apply_solariq_layout(fig, height=height, show_legend=False, margin=dict(l=84, r=18, t=22, b=56))


def fig_interpolation_comparison(t_interp: pd.DataFrame, height: int = 335) -> go.Figure:
    df = t_interp.copy()
    short_names = []
    for s in df["Configurazione"]:
        code = s.split(".")[0].strip()
        short_names.append({
            "A": "A<br>No interp.",
            "B0": "B0<br>Solo feat.",
            "B1": "B1<br>≤5 min",
            "B2": "B2<br>≤30 min",
            "B4": "B4<br>EdgeSafe",
        }.get(code, code))
    fig = go.Figure()
    fig.add_trace(go.Bar(x=short_names, y=df["WF_Score"], name="WF 2025", marker=dict(color=COLORS["blue"], cornerradius=5), text=[f"{v:.2f}" for v in df["WF_Score"]], textposition="outside", textfont=dict(size=10), hovertemplate="<b>%{x}</b><br>WF 2025: <b>%{y:.4f}</b><extra></extra>"))
    fig.add_trace(go.Bar(x=short_names, y=df["TE_all_AP"], name="AP Test (tutti)", marker=dict(color=COLORS["green"], cornerradius=5), text=[f"{v:.2f}" for v in df["TE_all_AP"]], textposition="outside", textfont=dict(size=10), hovertemplate="<b>%{x}</b><br>AP Test (tutti): <b>%{y:.4f}</b><extra></extra>"))
    fig.add_trace(go.Bar(x=short_names, y=df["TE_com_AP"], name="AP Test (comuni)", marker=dict(color=COLORS["gold"], cornerradius=5), text=[f"{v:.2f}" for v in df["TE_com_AP"]], textposition="outside", textfont=dict(size=10), hovertemplate="<b>%{x}</b><br>AP Test (comuni): <b>%{y:.4f}</b><extra></extra>"))
    fig.update_layout(barmode="group", bargap=0.22, bargroupgap=0.10)
    fig.update_yaxes(range=[0.55, 0.94], title="Metrica (score / AP)")
    return apply_solariq_layout(fig, height=height, legend_y=1.05, margin=dict(l=48, r=16, t=48, b=52))


def fig_geometry_comparison(t_geo_prof: pd.DataFrame, month_sel: int, height: int = 315) -> go.Figure:
    sub = t_geo_prof[t_geo_prof["mo"] == month_sel].sort_values("hr").copy()
    if sub.empty:
        return _empty_fig("Profilo mensile non disponibile.", height)
    sub["ora_lbl"] = sub["hr"].astype(int).map(lambda h: f"{h // 2:02d}:{(h % 2) * 30:02d}")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=sub["ora_lbl"], y=sub["q97"], mode="lines+markers", name="Osservato q97", line=dict(color=COLORS["text"], width=2.4), marker=dict(size=5.5)))
    fig.add_trace(go.Scatter(x=sub["ora_lbl"], y=sub["tracker_nominale"], mode="lines", name="Tracker nom.", line=dict(color=COLORS["green"], width=2.2)))
    fig.add_trace(go.Scatter(x=sub["ora_lbl"], y=sub["fisso_migliore_griglia"], mode="lines", name="Fisso 0°", line=dict(color=COLORS["gold"], width=1.8, dash="dash")))
    fig.add_trace(go.Scatter(x=sub["ora_lbl"], y=sub["fisso_sud_30"], mode="lines", name="Fisso sud 30°", line=dict(color=COLORS["red"], width=1.8, dash="dot")))
    fig.update_xaxes(title="Ora locale (fasce 30 min)", nticks=8)
    fig.update_yaxes(title="Irraggiamento (W/m²)")
    return apply_solariq_layout(fig, height=height, legend_y=1.06, margin=dict(l=52, r=16, t=48, b=44))
