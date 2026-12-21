"""Design tokens, plant metadata, and 14-feature physical glossary for SolarIQ.

Single source of truth: definitive Summer notebook (`ISBI_C2_Notebook_Estivo (1).ipynb`)
— standard L2-regularized Logistic Regression with 14 physically motivated features.
Thresholds, probabilities, and metrics are loaded dynamically from `data/` artifacts.
"""

APP_TITLE = "SolarIQ"
APP_SUBTITLE = "Monitoraggio storico e manutenzione predittiva · Impianto fotovoltaico 987,3 kWp"

# Luminous Apple-inspired natural energy palette (WCAG 2.2 AA verified on #FFFFFF and #F4F5F0)
COLORS = {
    "bg": "#F4F5F0",              # Warm alabaster / stone canvas
    "surface": "#FFFFFF",         # Pure crisp card surface
    "surface_soft": "#EEF2EB",    # Soft sage inset / track
    "surface_warm": "#FBF9F2",    # Subtle solar-warm tint
    "border": "#E2E6DE",          # Hairline neutral border
    "border_strong": "#CDD5C9",   # Interactive hover border
    "text": "#1C221E",            # Primary ink (contrast 15.8:1 on white)
    "muted": "#57625A",           # Secondary ink (contrast 6.1:1 on white — WCAG AA)
    "subtle": "#6E7871",          # Tertiary label (contrast 4.6:1 on white — WCAG AA)
    "green": "#2F664B",           # Primary solar forest green (contrast 6.6:1 on white)
    "green_light": "#428362",     # Lighter graphical green
    "sage": "#DDEADC",            # Soft sage accent fill
    "sage_deep": "#C5DBC6",       # Slightly deeper sage highlight
    "gold": "#E5B536",            # Solar gold graphic accent
    "gold_soft": "#FBF2D6",       # Soft warm solar badge tint
    "gold_text": "#925E07",       # WCAG AA accessible amber-gold text (5.3:1)
    "blue": "#3B7097",            # Electric / telemetry blue (contrast 5.3:1)
    "blue_soft": "#E5EFF7",       # Soft blue tint
    "amber": "#D97706",           # Warning graphical orange
    "amber_text": "#9A4D06",      # Warning text (contrast 5.6:1)
    "amber_soft": "#FEF3DF",      # Soft warning tint
    "red": "#C83D42",             # Criticality graphical red
    "red_text": "#A62B30",        # Criticality text (contrast 6.2:1)
    "red_soft": "#FDECEC",        # Soft criticality tint
    "slate": "#7C867F",           # Neutral baseline / excluded graphic tone
    "slate_soft": "#ECEFE9",      # Excluded / neutral surface
    "grid": "rgba(28, 34, 30, 0.08)",
}

# Semantic colors kept strictly consistent across all pages and visualizations
SEMANTIC = {
    "TP": "#2F664B",        # Forest green — Anomalia correttamente individuata
    "FP": "#D97706",        # Amber — Falso allarme preventivo
    "FN": "#C83D42",        # Red — Anomalia non rilevata
    "TN": "#8A968E",        # Calm sage-slate — Giornata normale confermata
    "ANOMALY": "#C83D42",   # Red — Evento termico osservato (ERROR1 & 128)
    "NORMAL": "#2F664B",    # Forest green — Giornata normale (copertura 100%)
    "EXCLUDED": "#9AA39C",  # Stone grey — Giornata esclusa / dati incompleti
    "ALARM": "#D97706",     # Amber — Avviso preventivo
    "YEAR_2025": "#3B7097", # Calm blue — Estate / Anno 2025
    "YEAR_2026": "#2F664B", # Forest green — Estate / Anno 2026
}

# Static physical configuration of the industrial photovoltaic plant
PLANT_INFO = {
    "total_kwp": 987.3,
    "inv5_kwp": 116.1,
    "peer_kwp": 96.75,
    "n_inverters": 10,
    "n_pyranometers": 2,
    "sampling_min": 5,
    "n_peers_pre25": 7,
    "peers_pre25": ["Inverter3", "Inverter4", "Inverter6", "Inverter7", "Inverter8", "Inverter9", "Inverter10"],
    "excluded_peers": ["Inverter1", "Inverter2"],
    "target_device": "Inverter5",
    "target_bit": "ERROR1 & 128",
    "issue_time": "23:55 (Europe/Rome)",
    "summer_months": [6, 7, 8],
}

# Four physical variable families of the 14 definitive predictors
CHANNEL_META = {
    "A_Esposizione": {
        "label": "Esposizione elettrotermica",
        "short": "Esposizione elettrotermica",
        "color": "#3B7097",
        "desc": "Livello atteso e picco diurno della sollecitazione congiunta di corrente e temperatura.",
    },
    "B_Variabilita_PM": {
        "label": "Variabilità e rampe di corrente",
        "short": "Variabilità e rampe",
        "color": "#D97706",
        "desc": "Oscillazioni di irraggiamento e bruschi recuperi di corrente nel pomeriggio.",
    },
    "C_Residui_Clean": {
        "label": "Residui elettrici (Inverter5 vs pari)",
        "short": "Residui elettrici",
        "color": "#2F664B",
        "desc": "Differenze di potenza, tensione DC e corrente di Inverter5 rispetto ai pari in regime pulito.",
    },
    "D_Termica_Dissipazione": {
        "label": "Comportamento e dissipazione termica",
        "short": "Comportamento termico",
        "color": "#C83D42",
        "desc": "Sovratemperatura di Inverter5 rispetto ai pari, indicatore empirico ΔT/P e variazioni giornaliere.",
    },
}

# Plain-Italian and scientific glossary strictly for the 14 definitive features
FEATURE_INFO = {
    "M_plat_phys": {
        "short": "Sollecitazione elettrotermica attesa",
        "plain_pos": "Elevata sollecitazione elettrotermica attesa",
        "plain_neg": "Sollecitazione elettrotermica attesa contenuta",
        "unit": "A eq.",
        "channel": "A_Esposizione",
        "explain": (
            "Valore atteso di plateau dell'indice empirico M(t) = I_dem(t) + α·(T_peer(t) − 60), "
            "stimato dal riferimento geometrico nominale, resa elettrica e temperatura dei pari."
        ),
    },
    "M_mid_max": {
        "short": "Picco elettrotermico a mezzogiorno (12:00–13:55)",
        "plain_pos": "Elevato picco elettrotermico a mezzogiorno",
        "plain_neg": "Picco elettrotermico moderato a mezzogiorno",
        "unit": "A eq.",
        "channel": "A_Esposizione",
        "explain": (
            "Massimo giornaliero dell'indice empirico M(t) nella fascia centrale 12:00–13:55 del giorno di emissione."
        ),
    },
    "log_Potential_load": {
        "short": "Esposizione a carico elevato (>90 kW)",
        "plain_pos": "Prolungata esposizione ad alto carico elettrico",
        "plain_neg": "Esposizione ridotta alle fasce di carico più elevate",
        "unit": "log(kWh)",
        "channel": "A_Esposizione",
        "explain": (
            "Logaritmo dell'energia potenziale giornaliera stimata dai pari oltre la soglia di 90 kW "
            "(equivalente scalato su Inverter5)."
        ),
    },
    "sd6_max_ewma3": {
        "short": "Variabilità della corrente (media 3 giorni)",
        "plain_pos": "Elevata variabilità della corrente negli ultimi giorni",
        "plain_neg": "Andamento elettrico stabile negli ultimi giorni",
        "unit": "A",
        "channel": "B_Variabilita_PM",
        "explain": (
            "Media esponenziale (3 giorni) della massima deviazione standard su 30 minuti della corrente di riferimento dei pari."
        ),
    },
    "ramp_pm_up": {
        "short": "Rampa di corrente pomeridiana (14:30–19:00)",
        "plain_pos": "Forte rampa di corrente nel pomeriggio",
        "plain_neg": "Assenza di brusche rampe di corrente nel pomeriggio",
        "unit": "A / 5 min",
        "channel": "B_Variabilita_PM",
        "explain": (
            "Massimo incremento positivo della corrente di riferimento in 5 minuti nel pomeriggio "
            "(tipico dei recuperi rapidi dopo passaggio nuvoloso)."
        ),
    },
    "kt_std_d1": {
        "short": "Aumento della variabilità dell'irraggiamento",
        "plain_pos": "Aumento dell'instabilità dell'irraggiamento rispetto a ieri",
        "plain_neg": "Irraggiamento più regolare rispetto al giorno precedente",
        "unit": "Δ kt",
        "channel": "B_Variabilita_PM",
        "explain": (
            "Variazione giornaliera della dispersione dell'indice di chiarezza atmosferica kt "
            "(distingue transizioni verso cielo variabile)."
        ),
    },
    "P_resid_adj_q10_clean": {
        "short": "Scarto di potenza di Inverter5 rispetto ai pari",
        "plain_pos": "Scostamento negativo di potenza di Inverter5 rispetto ai pari",
        "plain_neg": "Potenza di Inverter5 allineata al riferimento dei pari",
        "unit": "kW",
        "channel": "C_Residui_Clean",
        "explain": (
            "10° percentile del residuo di potenza AC di Inverter5 rispetto alla stima scalata dai pari "
            "in regime pulito (flag=0, STATE1=4), detrendizzato su 14 giorni."
        ),
    },
    "U_res_ewma5_adj": {
        "short": "Scarto di tensione DC rispetto ai pari",
        "plain_pos": "Scostamento della tensione DC di Inverter5 dai pari",
        "plain_neg": "Tensione DC di Inverter5 coerente con i pari",
        "unit": "V",
        "channel": "C_Residui_Clean",
        "explain": (
            "Scostamento della tensione U_DC1 di Inverter5 rispetto alla mediana dei pari, "
            "normalizzato rispetto a una media esponenziale storica per attenuare derive lente."
        ),
    },
    "I_ratio_clean_q90": {
        "short": "Rapporto di corrente Inverter5 / pari",
        "plain_pos": "Rapporto di corrente Inverter5/pari associato a maggior rischio",
        "plain_neg": "Rapporto di corrente Inverter5/pari associato a minor rischio",
        "unit": "ratio",
        "channel": "C_Residui_Clean",
        "explain": (
            "90° percentile del rapporto tra corrente AC massima di Inverter5 e corrente di riferimento dei pari in regime pulito."
        ),
    },
    "T_excess_adj_q90_clean": {
        "short": "Sovratemperatura di Inverter5 rispetto ai pari",
        "plain_pos": "Profilo di sovratemperatura di Inverter5 associato a maggior rischio",
        "plain_neg": "Profilo di sovratemperatura di Inverter5 associato a minor rischio",
        "unit": "°C",
        "channel": "D_Termica_Dissipazione",
        "explain": (
            "90° percentile della differenza termica di Inverter5 rispetto ai pari in regime pulito, "
            "detrendizzata per fascia di carico su 14 giorni."
        ),
    },
    "T_exc_per_kW_clean": {
        "short": "Indicatore termico empirico ΔT / P",
        "plain_pos": "Indicatore empirico ΔT/P su valori associati a maggior rischio",
        "plain_neg": "Indicatore empirico ΔT/P su valori associati a minor rischio",
        "unit": "°C / kW",
        "channel": "D_Termica_Dissipazione",
        "explain": (
            "Rapporto empirico tra sovratemperatura di Inverter5 e potenza erogata (>40 kW) in regime pulito: "
            "indicatore del comportamento termico, non misura certificata di resistenza termica."
        ),
    },
    "TexcKW_ewma10_adj": {
        "short": "Variazione recente dell'indicatore termico ΔT / P",
        "plain_pos": "Variazione recente del comportamento termico ΔT/P",
        "plain_neg": "Comportamento termico ΔT/P coerente con la media recente",
        "unit": "Δ °C / kW",
        "channel": "D_Termica_Dissipazione",
        "explain": (
            "Scostamento giornaliero dell'indicatore empirico ΔT/P rispetto alla sua media esponenziale storica."
        ),
    },
    "T_exc_d1": {
        "short": "Variazione giornaliera della sovratemperatura",
        "plain_pos": "Variazione della sovratemperatura tra ieri e oggi (rischio ↑)",
        "plain_neg": "Variazione della sovratemperatura tra ieri e oggi (rischio ↓)",
        "unit": "Δ °C",
        "channel": "D_Termica_Dissipazione",
        "explain": (
            "Differenza su 1 giorno del 90° percentile della sovratemperatura di Inverter5 rispetto ai pari."
        ),
    },
    "T_pm_lo_d1": {
        "short": "Variazione della temperatura serale (17:00–20:00)",
        "plain_pos": "Variazione termica serale associata a maggior rischio stimato",
        "plain_neg": "Andamento termico serale associato a minor rischio stimato",
        "unit": "Δ °C",
        "channel": "D_Termica_Dissipazione",
        "explain": (
            "Variazione giornaliera della temperatura mediana dei pari nella fascia 17:00–20:00."
        ),
    },
}

# Period options shared consistently across pages
PERIOD_OPTIONS = [
    ("all", "Tutto"),
    ("est25", "Estate 2025"),
    ("est26", "Estate 2026"),
    ("y2025", "2025"),
    ("y2026", "2026"),
]

PERIOD_FULL_LABELS = {
    "all": "Tutto il periodo (2025–2026)",
    "est25": "Estate 2025 (Giu–Ago)",
    "est26": "Estate 2026 (Giu–Ago)",
    "y2025": "Anno 2025 (Gen–Dic)",
    "y2026": "Anno 2026 (Gen–Ott)",
}
