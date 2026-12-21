# SolarIQ — Monitoraggio Fotovoltaico & Manutenzione Predittiva

Dashboard di Business Intelligence interattiva sviluppata con **Streamlit** e **Plotly** per il progetto del corso **Information Systems & Business Intelligence (ISBI)** della Prof.ssa Flora Amato (Università degli Studi di Napoli Federico II — Traccia C2).

La dashboard adotta un **design system chiaro e luminoso** ispirato alle interfacce Apple e al settore dell'energia solare industriale, organizzato secondo il principio di **Progressive Disclosure a 3 livelli** (visione immediata → approfondimenti interattivi in finestra modale → metodologia scientifica). Tutti i risultati provengono esclusivamente dagli artefatti pre-esportati da `ISBI_C2_Notebook_Estivo (1).ipynb`.

---

## Modello e ambito del progetto

- **Impianto:** parco fotovoltaico industriale da `987,3 kWp` (`10` inverter + `2` piranometri, passo `5` minuti, storico `2025-01-01 → 2026-10-21`).
- **Target predittivo:** presenza il giorno successivo ($t+1$) di almeno un evento termico `ERROR1 & 128` su **Inverter5** (`116,1 kWp`).
- **Modello definitivo:** Regressione logistica standard con regolarizzazione L2 (`14` variabili fisicamente motivate raggruppate in 4 famiglie).
- **Protocollo:** addestramento su **Estate 2025** (`85` giornate, `46` positive), validazione cronologica Walk-Forward 2025 (`WF Score = 0,8390`, `AP = 0,8370`, `ROC-AUC = 0,8089`), test retrospettivo su **Estate 2026** (`86` giornate, `18` positive: `AP = 0,7134`, `ROC-AUC = 0,8824`).
- **Soglie decisionali (fissate sul solo 2025, modificabili solo in Previsioni e Prestazioni):**
  - **Soglia Youden 2025 (`0,5698`):** `15/18` giornate anomale individuate, `8` falsi allarmi, `3` mancate, `60` normali (`Precision 65,22%`, `Recall 83,33%`, `F1 0,7317`, `Recall episodi 93,02%`, anticipo medio `12,72 ore`).
  - **Soglia standard (`0,50`):** `15/18` giornate anomale individuate, `14` falsi allarmi, `3` mancate, `54` normali (`Precision 51,72%`, `Recall 83,33%`, `F1 0,6383`).
- **Natura del sistema:** analisi storica e simulazione Day-Ahead offline (non collegata in tempo reale all'impianto). Le immagini fotografiche in `assets/` sono asset locali illustrativi di impianti fotovoltaici industriali (non fotografie dell'impianto reale) e funzionano interamente offline.

---

## Installazione delle dipendenze

```bash
cd solariq_dashboard

# 1. Solo avvio della dashboard (Streamlit, Plotly, Pandas, NumPy)
pip install -r requirements.txt

# 2. Facoltativo: solo per rigenerare data/ dai file grezzi
pip install -r requirements-data.txt
```

---

## Avvio rapido su macOS / Linux

```bash
cd solariq_dashboard
./run_dashboard.sh
```

---

## Rigenerazione degli artefatti dal notebook definitivo

```bash
cd solariq_dashboard
python scripts/prepare_dashboard_data.py \
  --consegna ../ISBI_C2_Consegna_Estiva.zip \
  --raw-zip ../datasets-20261207T100634Z-1-001.zip
```

---

## Struttura della dashboard (5 pagine · navigazione superiore)

1. **`Panoramica`** — Hero fotografica industriale compatta, filtro periodo, 4 KPI essenziali cliccabili, andamento della produzione energetica, griglia interattiva dei 10 inverter (con scheda dettagliata in finestra modale) e confronto resa/anomalie.
2. **`Anomalie`** — 4 KPI cliccabili con finestre modali per definizioni, istogramma delle durate e confronto Estate 2025 vs 2026; andamento mensile, calendario giornaliero, sintesi fisica (con boxplot completi in modale) e ispezione reale a 5 minuti per singola giornata anomala.
3. **`Previsioni`** — Simulazione Day-Ahead centrata su una grande card predittiva e sui 3 fattori principali (senza alcuna anticipazione dell'esito né graduatoria estiva prima della rivelazione), pulsante *«Perché questa previsione?»* (finestra modale con tutti i 14 contributi al logit) e CTA *«Mostra esito reale»*; registro retrospettivo separato.
4. **`Prestazioni`** — Sintesi operativa immediata (`15/18` anomalie, `8` falsi allarmi, `93,02%` episodi, `12,72 ore` anticipo, matrice di confusione leggibile e baseline operative) + vista dedicata *«Valutazione tecnica»* con AP, ROC-AUC, F1, curve ROC/PR, calibrazione Platt25, Walk-Forward 2025, Bootstrap 7g, oracoli controfattuali e coefficienti delle 14 variabili.
5. **`Qualità dei dati`** — Distinzione trasparente tra copertura slot (`99,2%`) e giornate complete (`95,1%`, `627/659`), affidabilità piranometri, controlli temporali (*«Superati»* con dettaglio Dual-Cutoff al click), 3 schede cliccabili per gli esercizi comuni e approfondimenti su interpolazione e confronto geometrico 2025.

---

## Esecuzione dei test automatici

```bash
cd solariq_dashboard
python3 tests/verify_metrics_integrity.py
python3 tests/test_app_functional.py
```

---

## Struttura del progetto

```text
solariq_dashboard/
├── .streamlit/config.toml          # Tema chiaro luminoso (protezioni CORS/XSRF attive)
├── app.py                          # Entry-point con navigazione superiore minimale
├── assets/
│   ├── hero_solar_plant.webp       # Fotografia industriale offline (hero)
│   └── industrial_inverter_field.webp # Fotografia industriale offline (scheda inverter)
├── requirements.txt                # Dipendenze di runtime
├── requirements-data.txt           # Dipendenze per rigenerare data/
├── run_dashboard.sh                # Script di avvio rapido
├── scripts/
│   └── prepare_dashboard_data.py   # Importazione artefatti definitivi ed estrazione descrittiva
├── src/
│   ├── config.py                   # Design token chiari WCAG AA, metadati e glossario 14 feature
│   ├── icons.py                    # Icone lineari SVG (stile Lucide)
│   ├── data_loader.py              # Caricamento dati centralizzato con cache
│   ├── metrics.py                  # Metriche predittive e soglie dinamiche 2025
│   ├── ui.py                       # CSS Apple-style, top-nav, hero e componenti UI
│   ├── charts.py                   # Grafici Plotly chiari con toolbar pulita
│   └── pages/
│       ├── overview.py             # Panoramica
│       ├── anomalies.py            # Anomalie
│       ├── predictive_monitoring.py# Previsioni
│       ├── model_evaluation.py     # Prestazioni
│       └── data_quality.py         # Qualità dei dati
├── data/                           # Artefatti ufficiali esportati dal notebook Estivo definitivo
└── tests/
    ├── verify_metrics_integrity.py # 208 controlli di integrità e corrispondenza col notebook
    └── test_app_functional.py      # Test funzionali Streamlit AppTest
```

*(Una copia di backup della precedente versione scura è conservata in `../solariq_dashboard_backup_dark/`.)*
