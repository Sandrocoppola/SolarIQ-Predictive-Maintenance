# SolarIQ — Physics-Informed Predictive Maintenance for Photovoltaic Systems

**Interpretable machine learning · Industrial time-series analysis · Business Intelligence**

SolarIQ is an academic decision-support system for anticipating thermal anomalies in an industrial photovoltaic plant. It combines physical modeling, time-series feature engineering, an interpretable classifier and an interactive dashboard to estimate the risk of a thermal event **one day in advance**.

Developed for the **Information Systems & Business Intelligence** course (C2) at the University of Naples Federico II, academic year 2026/27.

![SolarIQ dashboard overview](dashboard/screenshots/01_panoramica.png)

## Highlights

| Retrospective summer 2026 benchmark | Result |
| --- | ---: |
| Average Precision (AP) | **0.7134** |
| ROC-AUC | **0.8824** |
| Positive days identified | **15 / 18** |
| Episodes covered | **40 / 43 (93.02%)** |
| Mean lead time for covered episodes | **12.72 hours** |
| False alarms (historical Youden threshold) | **8** |

The 2026 data were consulted during earlier exploratory work. These are **retrospective benchmark results, not a fully blind independent test**.

## The problem

The plant has 10 inverters and two irradiance sensors. The monitored unit, Inverter5, has 20% more installed PV capacity than its peers (116.1 vs 96.75 kWp). The objective is to predict whether its next calendar day will contain an event identified by bit 128 of the `ERROR1` register.

At 23:55 on day *t*, the system estimates risk for day *t+1* from measurements available by that time. The operational model does not use external weather forecasts or actual target-day measurements.

## End-to-end methodology

1. **Data acquisition and quality:** ingest Parquet telemetry (1,893,320 inverter records and 378,664 sensor records over 659 calendar days), align the five-minute grid, reconcile energy counters, classify missing intervals, and distinguish fleet-wide error codes from thermal events.
2. **Peer benchmarking:** normalize energy yield by installed kWp, compare each inverter against the fleet median, and select seven reliable reference inverters using pre-summer 2025 observations only. Estimate potential current from the peer median, accounting for the 1.20 capacity ratio.
3. **Physics-informed modeling:** compare a nominal single-axis tracker irradiance envelope against fixed-panel alternatives, then construct the electrothermal stress index `M = I_dem + alpha_T * (T_peer - 60°C)`. The reference thermal coefficient is 0.4119 A/°C (estimated from summer 2025; refitted within historical folds as required).
4. **Feature engineering:** aggregate five-minute observations into 14 daily predictors across electrical/thermal stress, variability and irradiance, electrical residuals and thermal behavior. Historical rolling references are shifted to exclude future information. The main model does not interpolate raw signals or relabel incomplete days.
5. **Machine learning:** median imputation, standardization and L2-regularized logistic regression; feature redundancy analysis and comparison of 17, 14 and 13 predictors on historical data. Five purged walk-forward folds produce out-of-fold predictions for model assessment, threshold selection and calibration.
6. **Evaluation:** compare with persistence, current-day temperature, a compact physics-based logistic model and a regularized Random Forest. Use a paired block bootstrap for uncertainty and separate intentionally future-aware diagnostic oracles from usable day-ahead models.
7. **Business Intelligence:** export CSV/JSON artifacts to a Streamlit dashboard, keeping prediction, observed outcomes, model evaluation and data-quality diagnostics distinct.

### Physical model

The nominal tracker matches the observed upper irradiance profile in summer 2025 better than the evaluated fixed configurations. These results concern an **irradiance envelope**, not directly a forecast of AC power, and do not establish the plant's actual tracker geometry.

| Geometry | R² | RMSE (W/m²) |
| --- | ---: | ---: |
| Nominal single-axis tracker | 0.9787 | 30.45 |
| Best fixed configuration on evaluated grid | -0.1113 | 220.21 |
| South-facing fixed 30° | -0.7537 | 276.63 |

![Original notebook geometry comparison](figures/fig3a_geometria_irraggiamento.png)

### Model evaluation

| Split | Available predictions | Positive days | AP | ROC-AUC |
| --- | ---: | ---: | ---: | ---: |
| Summer 2025 training (in-sample) | 85 | 46 | 0.8832 | 0.8657 |
| 2025 purged walk-forward (OOF) | 64 | 35 | 0.8370 | 0.8089 |
| Summer 2026 retrospective benchmark | 86 | 18 | 0.7134 | 0.8824 |

The change from 54.1% to 20.9% positive days, along with a decline in event persistence, illustrates the year-to-year distribution shift. The random-ranking AP reference for the benchmark is approximately 0.209.

| Operational classifier | 2026 AP |
| --- | ---: |
| Current-day temperature | 0.1729 |
| Persistence | 0.2183 |
| Compact physics-based logistic regression | 0.3658 |
| Random Forest (14 features) | 0.5286 |
| **SolarIQ logistic regression (14 features)** | **0.7134** |

![Original precision-recall, ROC and risk timeline](figures/fig6_performance_est26_M_FINAL_14f.png)

For an operational decision, the Youden threshold (0.5698, derived from 2025 OOF probabilities) reduces 2026 false alarms from 14 to 8, while retaining 15 detected positive days. Precision rises from 51.72% to 65.22%; recall remains 83.33%. The threshold was not tuned on the 2026 scores in the final evaluation procedure.

## Interactive dashboard

The offline dashboard provides five Italian-language views:

- **Panoramica:** plant KPI, energy production and individual inverter details.
- **Anomalie:** thermal events, time patterns and five-minute telemetry.
- **Previsioni:** historical day-ahead simulation with model explanations and separately revealed ground truth.
- **Prestazioni:** decision thresholds, confusion matrix, ranking metrics, calibration and baselines.
- **Qualità dei dati:** completeness, sensor quality, interpolation and temporal-validation checks.

![Prediction simulation](dashboard/screenshots/03_previsioni_simulazione.png)

## Repository structure

```text
SolarIQ/
├── README.md
├── requirements-notebook.txt
├── notebooks/
│   └── solariq_thermal_events.ipynb  # Executed final summer notebook
├── dashboard/                       # Streamlit code, exports, assets and tests
│   ├── app.py
│   ├── src/
│   ├── data/
│   ├── scripts/
│   ├── screenshots/
│   └── tests/
├── presentation/
│   ├── SolarIQ_20_slides.pptx
│   ├── SolarIQ_extended_24_slides.pptx
│   └── SolarIQ_extended_24_slides.pdf
├── figures/                         # Original notebook figures
└── data/
    └── README.md                    # Raw data acquisition instructions
```

## Getting started

### Run the dashboard locally

From the repository root, using Python 3.11 or later:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r dashboard/requirements.txt
cd dashboard
python -m streamlit run app.py
```

The packaged derived data support the offline dashboard without downloading raw telemetry or retraining. It is not connected to a live plant.

### Reproduce the notebook

1. Install the dependencies with `python -m pip install -r requirements-notebook.txt`.
2. Obtain authorized copies of the 2025 and 2026 course datasets; see [data instructions](data/README.md).
3. Open [the notebook](notebooks/solariq_thermal_events.ipynb) in Jupyter or Google Colab and run cells in order. The notebook supports the `ISBI_DATA_DIR` environment variable or the original Google Drive layout.
4. The notebook generates reports, figures, dashboard data and `ISBI_C2_Consegna_Estiva.zip` in the current working directory. To regenerate all dashboard data, follow [the dashboard guide](dashboard/README.md); the preparation script also needs the authorized raw dataset archive.

The saved notebook already contains its original outputs for inspection.

### Automated checks

From the repository root:

```bash
python -m pip install -r dashboard/requirements.txt
python dashboard/tests/verify_metrics_integrity.py
python dashboard/tests/test_app_functional.py
```

The integrity suite verifies numerical consistency, threshold policies, model-version identity and data artifacts. All 215 integrity checks passed when assembling this repository. Functional UI tests are supplied but require Streamlit and Plotly; the packaging environment did not contain them.

## Presentations and documentation

- [20-slide project presentation](presentation/SolarIQ_20_slides.pptx)
- [Extended 24-slide technical presentation (PDF)](presentation/SolarIQ_extended_24_slides.pdf)
- [Extended editable presentation](presentation/SolarIQ_extended_24_slides.pptx)
- [Original notebook](notebooks/solariq_thermal_events.ipynb)
- [Dashboard documentation](dashboard/README.md)

## Limitations and future work

The small number of positive days, year-to-year changes, lack of future weather observations, and previous exploration of 2026 constrain the evidence for generalization. A genuinely unseen season is needed for independent validation. The nominal tracker, engineering features and error-code interpretation are empirical/physical proxies, not proof of the underlying cause of an event. Future work could add independent temporal validation, weather forecasts available at issuance time, improved data coverage and prospective maintenance trials.

## Data and attribution

This is an academic project based on course-provided photovoltaic telemetry. Raw data are not included. Derived data, figures, notebook outputs and presentation materials may also be subject to course/data-provider restrictions; retain this repository privately unless redistribution permission has been verified. No open-source license is asserted without agreement from the relevant contributors and rights holders.

Course reference: Flora Amato, *Anomaly detection & Time Series Forecasting di un impianto fotovoltaico*, ISBI, University of Naples Federico II.
