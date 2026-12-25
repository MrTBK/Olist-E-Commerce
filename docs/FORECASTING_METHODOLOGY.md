# Forecasting Methodology and Leakage-Free Benchmark

**Script:** `src/forecasting.py`  
**Output:** `data/warehouse/Fact_Forecast.csv` (80 rows), `data/warehouse/forecast_metrics.json`, SQLite table `Fact_Forecast`.  
**Target series:** Monthly delivered product revenue (`BRL`), 20 complete months (`2017-01` .. `2018-08`). Sparse edge months (`2016-09..2016-12`, `2018-09..2018-10`) are excluded because they capture partial launch/tail activity rather than full monthly demand.

---

## 1. Original Defect (Reproduced & Fixed)

The original implementation suffered from **selection leakage** and narrow model coverage:
- It computed backtest errors on `2018-05..2018-08`, selected Top-3 models and inverse-MAPE weights using **those same 4 months**, and reported the ensemble error on those same 4 months.
- Only 4 models were evaluated (no `Naive`, `Moving_Avg_3`, `SES`, or `Holt`).
- `Theta` used hardcoded `alpha = 0.5`.
- Forced Top-3 pulled in `AR1_Drift` (`25.72%` MAPE), making the ensemble (`13.00%` MAPE) worse than `Theta` (`10.07%`) and `Damped_Holt` (`10.81%`).

Original numbers were **reproduced exactly** on `2018-05..2018-08`: `Seasonal_Naive = 44.76%` MAPE, `AR1_Drift = 25.72%` MAPE, `Damped_Holt = 10.81%` MAPE. Tuning `Theta`'s `alpha` strictly inside each training fold improved `Theta` from `10.07%` to **`9.40%` MAPE**.

---

## 2. Leakage-Free 3-Stage Chronological Design

1. **Validation window (rolling-origin 1-step-ahead):** `2018-01` .. `2018-04` (4 folds). All hyperparameters (`alpha`, `beta`, `phi`), model selection, and ensemble weights are fit **strictly on expanding prefixes ending before the forecast month**.
2. **Hold-out test window (untouched rolling-origin 1-step-ahead):** `2018-05` .. `2018-08` (4 folds). **Never** used to tune parameters, rank candidates, or weight ensembles.
3. **Final forecast horizon:** Refit on all 20 complete months (`2017-01..2018-08`) to forecast 6 months (`2018-09..2019-02`).

**Metrics:** MAE (BRL), RMSE (BRL), WAPE (`SUM(|e|) / SUM(|y|) * 100`), and zero-safe MAPE (skips `actual == 0` with counter `mape_zero_actuals_skipped`; `0` zeros occurred in this series).

---

## 3. Results — Regime Shift Discovered

### Validation Window (`2018-01 .. 2018-04`, growth phase)

| Model | WAPE (%) | MAPE (%) | MAE (BRL) | RMSE (BRL) |
|---|---:|---:|---:|---:|
| `Ensemble_Top3_Val` *(Holt 40.45%, AR1_Drift 30.10%, Theta 29.45%)* | **5.14** | 5.45 | 47,231.94 | 63,825.56 |
| `Holt` *(best single model on Validation)* | 5.41 | 5.79 | 49,739.40 | 71,912.11 |
| `Ensemble_Top2_Val` *(Holt 57.33%, AR1_Drift 42.67%)* | 6.04 | 6.34 | 55,558.94 | 70,594.02 |
| `AR1_Drift` | 7.27 | 7.46 | 66,815.09 | 78,083.21 |
| `Theta` *(tuned alpha)* | 7.43 | 7.59 | 68,299.28 | 75,557.61 |
| `Damped_Holt` | 8.55 | 8.76 | 78,589.19 | 97,233.51 |
| `SES` | 10.20 | 10.17 | 93,743.69 | 103,120.94 |
| `Moving_Avg_3` | 10.60 | 10.51 | 97,511.52 | 103,863.64 |
| `Naive` | 12.07 | 12.19 | 110,979.16 | 128,069.36 |
| `Seasonal_Naive` | 71.56 | 71.72 | 658,020.54 | 664,262.21 |

### Untouched Hold-Out Test Window (`2018-05 .. 2018-08`, plateau phase: `978k -> 856k -> 868k -> 839k BRL`)

| Model | WAPE (%) | MAPE (%) | MAE (BRL) | RMSE (BRL) |
|---|---:|---:|---:|---:|
| **`Naive`** *(simple baseline)* | **4.71** | **4.87** | 41,682.46 | 62,797.90 |
| **`SES`** *(level smoothing)* | **5.22** | **5.35** | 46,186.92 | 62,244.76 |
| `Moving_Avg_3` | 8.52 | 8.60 | 75,387.53 | 78,360.00 |
| `Theta` *(tuned alpha)* | 9.13 | 9.40 | 80,790.01 | 94,496.51 |
| `Damped_Holt` | 10.49 | 10.81 | 92,855.99 | 108,404.56 |
| `Holt` | 11.31 | 11.48 | 100,072.45 | 115,433.16 |
| `Ensemble_Top3_Val` *(selected by Validation)* | 14.86 | 15.15 | 131,501.21 | 141,623.81 |
| `Ensemble_Top2_Val` | 17.25 | 17.55 | 152,671.53 | 162,376.90 |
| `AR1_Drift` | 25.24 | 25.72 | 223,354.58 | 232,656.94 |
| `Seasonal_Naive` | 44.99 | 44.76 | 398,146.70 | 405,181.22 |

---

## 4. Scientific Interpretation & Forecast Selection

- **Why the validation winner overshot on test:** During `2017-01..2018-04`, monthly revenue grew steeply (`109k -> 978k BRL`). Models with linear trend terms (`Holt`, `AR1_Drift`, `Theta`) dominated Validation (`5.14%`–`7.43%` WAPE). Starting `2018-05`, growth flattened (`978k -> 856k -> 868k -> 839k BRL`). Trend extrapolation overshot on the untouched Hold-Out Test (`Ensemble_Top3_Val`: `14.86%` WAPE; `AR1_Drift`: `25.24%` WAPE), while simple level models dominated (`Naive`: `4.71%`, `SES`: `5.22%`, `Moving_Avg_3`: `8.52%`).
- **Anti-leakage integrity:** We do **NOT** retroactively replace the Validation winner using the Hold-Out Test set and claim unbiased error. Instead, `Fact_Forecast` preserves all 8 models + both validation ensembles, explicitly tags `is_selected = 1` on `Ensemble_Top3_Val` (the strict Validation winner), and reports its true **14.86% Hold-Out Test WAPE** alongside every baseline.
- **Operational recommendation:** Because the final 4 observed months show a plateau (structural shift), business planners should **not** rely solely on aggressive linear trend extrapolation. Compare `Ensemble_Top3_Val` (`910k–993k BRL`) as an **upside growth scenario** against `SES` / `Naive` as a **conservative baseline**.

---

## 5. Prediction Intervals & Limitations

- **Interval formula:** Approximate Gaussian random-walk-scaled intervals `yhat ± z * s * sqrt(h)` (`z = 1.2816` for 80%, `1.96` for 95%), using empirical standard deviation `s = 82,198.67 BRL` across the **8 out-of-sample rolling-origin 1-step residuals** (`2018-01..2018-08`, `ddof = 1`). No hidden arbitrary floor is applied.
- **6-month horizon (`2018-09..2019-02`) for `Ensemble_Top3_Val`:** `910,389`, `937,081`, `954,139`, `967,962`, `980,700`, `993,073 BRL`.
- **Key limitations:**
  1. Only 20 complete monthly observations (< 2 full seasonal cycles); Seasonal Naive cannot learn real Black Friday seasonality from 1 peak (`2017-11`).
  2. Structural shift from rapid growth (2017–early 2018) to plateau (mid-2018) breaks linear-trend assumptions.
  3. Gaussian `sqrt(h)` intervals assume homoscedastic, uncorrelated errors estimated on only `n = 8` residuals.
  4. No exogenous variables (marketing budget, carrier strikes, pricing, holidays).
