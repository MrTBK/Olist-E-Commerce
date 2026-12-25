#!/usr/bin/env python3
"""Leakage-free classical statistical forecasting benchmark for Olist monthly revenue.

Methodology:
- Historical series: 20 complete months (2017-01 .. 2018-08), delivered product revenue (BRL).
  Partial edge months (2016-09..2016-12, 2018-09..2018-10) are excluded.
- Strict 3-stage chronological evaluation (zero selection leakage):
    1. Validation rolling-origin 1-step-ahead: 2018-01 .. 2018-04 (selects best model & weights)
    2. Final hold-out test rolling-origin 1-step-ahead: 2018-05 .. 2018-08 (never used for selection)
    3. Final refit on all 20 months -> 6-month forecast horizon (2018-09 .. 2019-02)
- 8 classical models + transparent Top-2 / Top-3 validation-weighted ensembles.
- Metrics: MAE, RMSE, zero-safe MAPE, WAPE.
- Selection rule: pick the single model or validation-weighted ensemble with the lowest
  Validation WAPE. Do not select an ensemble unless it outperforms the best single model.
"""

from __future__ import annotations

import csv
import json
import math
import pathlib
import sqlite3
from typing import Callable

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
WH_DIR = ROOT / "data" / "warehouse"
DB_PATH = WH_DIR / "olist_dw.sqlite"

VAL_STEPS = 4   # 2018-01 .. 2018-04
TEST_STEPS = 4  # 2018-05 .. 2018-08
HORIZON = 6     # 2018-09 .. 2019-02


def forecast_naive(y: np.ndarray, h: int) -> np.ndarray:
    return np.repeat(max(0.0, float(y[-1])), h)


def forecast_seasonal_naive(y: np.ndarray, h: int, season: int = 12) -> np.ndarray:
    n = len(y)
    out = np.zeros(h)
    for i in range(h):
        if n >= season:
            out[i] = y[(n - season + (i % season))]
        else:
            out[i] = y[-1]
    return np.maximum(0.0, out)


def forecast_moving_avg(y: np.ndarray, h: int, window: int = 3) -> np.ndarray:
    w = min(window, len(y))
    return np.repeat(max(0.0, float(np.mean(y[-w:]))), h)


def forecast_ses(y: np.ndarray, h: int) -> np.ndarray:
    best_sse = float("inf")
    best_alpha = 0.5
    for alpha in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9):
        level = float(y[0])
        sse = 0.0
        for t in range(1, len(y)):
            err = float(y[t]) - level
            sse += err * err
            level = alpha * float(y[t]) + (1.0 - alpha) * level
        if sse < best_sse:
            best_sse = sse
            best_alpha = alpha
    level = float(y[0])
    for t in range(1, len(y)):
        level = best_alpha * float(y[t]) + (1.0 - best_alpha) * level
    return np.repeat(max(0.0, level), h)


def _fit_holt(y: np.ndarray, phis: tuple[float, ...]) -> tuple[float, float, float, float, float]:
    best_sse = float("inf")
    best_params = (0.5, 0.1, phis[0])
    n_init = max(1, min(2, len(y) - 1))
    init_trend = (float(y[n_init]) - float(y[0])) / n_init
    for alpha in (0.2, 0.4, 0.6, 0.8):
        for beta in (0.05, 0.15, 0.3):
            for phi in phis:
                level = float(y[0])
                trend = init_trend
                sse = 0.0
                for t in range(1, len(y)):
                    pred = level + phi * trend
                    err = float(y[t]) - pred
                    sse += err * err
                    new_level = alpha * float(y[t]) + (1.0 - alpha) * pred
                    new_trend = beta * (new_level - level) + (1.0 - beta) * phi * trend
                    level, trend = new_level, new_trend
                if sse < best_sse:
                    best_sse = sse
                    best_params = (alpha, beta, phi)
    alpha, beta, phi = best_params
    level = float(y[0])
    trend = init_trend
    for t in range(1, len(y)):
        pred = level + phi * trend
        new_level = alpha * float(y[t]) + (1.0 - alpha) * pred
        new_trend = beta * (new_level - level) + (1.0 - beta) * phi * trend
        level, trend = new_level, new_trend
    return alpha, beta, phi, level, trend


def forecast_holt(y: np.ndarray, h: int) -> np.ndarray:
    _, _, _, level, trend = _fit_holt(y, (1.0,))
    return np.array([max(0.0, level + i * trend) for i in range(1, h + 1)])


def forecast_damped_holt(y: np.ndarray, h: int) -> np.ndarray:
    _, _, phi, level, trend = _fit_holt(y, (0.85, 0.92, 0.98))
    out = np.zeros(h)
    damp_sum = 0.0
    for i in range(1, h + 1):
        damp_sum += phi ** i
        out[i - 1] = max(0.0, level + damp_sum * trend)
    return out


def forecast_theta(y: np.ndarray, h: int) -> np.ndarray:
    """Assimakopoulos-Nikolopoulos Theta(0, 2) with SES alpha tuned on training data."""
    n = len(y)
    t = np.arange(n, dtype=float)
    slope, intercept = np.polyfit(t, y, 1)
    y2 = 2.0 * y - (intercept + slope * t)
    # Tune alpha strictly on training y2 SSE
    best_sse = float("inf")
    best_alpha = 0.5
    for alpha in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9):
        level = float(y2[0])
        sse = 0.0
        for i in range(1, n):
            err = float(y2[i]) - level
            sse += err * err
            level = alpha * float(y2[i]) + (1.0 - alpha) * level
        if sse < best_sse:
            best_sse = sse
            best_alpha = alpha
    level = float(y2[0])
    for i in range(1, n):
        level = best_alpha * float(y2[i]) + (1.0 - best_alpha) * level
    out = np.zeros(h)
    for i in range(1, h + 1):
        theta0 = intercept + slope * (n - 1 + i)
        out[i - 1] = max(0.0, 0.5 * (theta0 + level))
    return out


def forecast_ar1_drift(y: np.ndarray, h: int) -> np.ndarray:
    n = len(y)
    if n < 5:
        return forecast_naive(y, h)
    t = np.arange(n, dtype=float)
    slope, intercept = np.polyfit(t, y, 1)
    resid = y - (intercept + slope * t)
    x_lag = resid[:-1]
    x_cur = resid[1:]
    denom = float(np.dot(x_lag, x_lag))
    ar1 = float(np.dot(x_lag, x_cur) / denom) if denom > 1e-9 else 0.0
    ar1 = max(-0.85, min(0.85, ar1))
    last_r = float(resid[-1])
    out = np.zeros(h)
    for i in range(1, h + 1):
        last_r = ar1 * last_r
        out[i - 1] = max(0.0, intercept + slope * (n - 1 + i) + last_r)
    return out


MODELS: dict[str, Callable[[np.ndarray, int], np.ndarray]] = {
    "Naive": forecast_naive,
    "Seasonal_Naive": forecast_seasonal_naive,
    "Moving_Avg_3": forecast_moving_avg,
    "SES": forecast_ses,
    "Holt": forecast_holt,
    "Damped_Holt": forecast_damped_holt,
    "Theta": forecast_theta,
    "AR1_Drift": forecast_ar1_drift,
}


def compute_metrics(actuals: np.ndarray, preds: np.ndarray) -> dict[str, float | int | None]:
    """Compute MAE, RMSE, WAPE (%), and zero-safe MAPE (%)."""
    errs = actuals - preds
    abs_errs = np.abs(errs)
    mae = float(np.mean(abs_errs))
    rmse = float(np.sqrt(np.mean(errs ** 2)))
    sum_abs_act = float(np.sum(np.abs(actuals)))
    wape = float(np.sum(abs_errs) / sum_abs_act * 100.0) if sum_abs_act > 1e-9 else None
    nz = np.abs(actuals) > 1e-9
    mape_skipped_zeros = int(np.sum(~nz))
    mape = float(np.mean(abs_errs[nz] / np.abs(actuals[nz])) * 100.0) if np.any(nz) else None
    return {
        "mae_brl": round(mae, 2),
        "rmse_brl": round(rmse, 2),
        "wape_pct": round(wape, 2) if wape is not None else None,
        "mape_pct": round(mape, 2) if mape is not None else None,
        "mape_zero_actuals_skipped": mape_skipped_zeros,
    }


def rolling_one_step(values: np.ndarray, start_idx: int, end_idx: int) -> tuple[dict[str, np.ndarray], np.ndarray]:
    actuals = values[start_idx:end_idx]
    preds: dict[str, np.ndarray] = {}
    for name, fn in MODELS.items():
        p = [float(fn(values[:k], 1)[0]) for k in range(start_idx, end_idx)]
        preds[name] = np.array(p, dtype=float)
    return preds, actuals


def inv_wape_weights(val_metrics: dict[str, dict], top_k: int) -> dict[str, float]:
    ranked = sorted(
        [(m, d["wape_pct"]) for m, d in val_metrics.items() if d["wape_pct"] is not None],
        key=lambda x: x[1],
    )[:top_k]
    inv = sum(1.0 / max(w, 1e-6) for _, w in ranked)
    return {m: (1.0 / max(w, 1e-6)) / inv for m, w in ranked}


def next_month(ym: str, offset: int) -> str:
    y, m = int(ym[:4]), int(ym[5:7])
    total = (y * 12 + (m - 1)) + offset
    return f"{total // 12:04d}-{(total % 12) + 1:02d}"


def run_benchmark(months: list[str], values: np.ndarray) -> tuple[list[dict], dict]:
    n = len(values)
    assert n >= VAL_STEPS + TEST_STEPS + 8, f"Expected >= 16 complete months, got {n}"

    val_start = n - VAL_STEPS - TEST_STEPS
    val_end = n - TEST_STEPS
    test_start = n - TEST_STEPS
    test_end = n

    # Stage 1: Validation (strictly before hold-out test)
    val_preds, val_actuals = rolling_one_step(values, val_start, val_end)
    val_metrics = {name: compute_metrics(val_actuals, p) for name, p in val_preds.items()}

    # Build validation-selected ensembles (weights NEVER touch test set)
    w_top2 = inv_wape_weights(val_metrics, 2)
    w_top3 = inv_wape_weights(val_metrics, 3)
    val_preds["Ensemble_Top2_Val"] = sum(w * val_preds[m] for m, w in w_top2.items())
    val_preds["Ensemble_Top3_Val"] = sum(w * val_preds[m] for m, w in w_top3.items())
    val_metrics["Ensemble_Top2_Val"] = compute_metrics(val_actuals, val_preds["Ensemble_Top2_Val"])
    val_metrics["Ensemble_Top3_Val"] = compute_metrics(val_actuals, val_preds["Ensemble_Top3_Val"])

    # Stage 2: Untouched Hold-Out Test Evaluation
    test_preds, test_actuals = rolling_one_step(values, test_start, test_end)
    test_preds["Ensemble_Top2_Val"] = sum(w * test_preds[m] for m, w in w_top2.items())
    test_preds["Ensemble_Top3_Val"] = sum(w * test_preds[m] for m, w in w_top3.items())
    test_metrics = {name: compute_metrics(test_actuals, p) for name, p in test_preds.items()}

    # Honest winner selection strictly by lowest Validation WAPE
    best_single = min(MODELS.keys(), key=lambda m: val_metrics[m]["wape_pct"])
    selected_model = best_single
    for ens_name in ("Ensemble_Top2_Val", "Ensemble_Top3_Val"):
        if val_metrics[ens_name]["wape_pct"] < val_metrics[selected_model]["wape_pct"]:
            selected_model = ens_name

    # Approximate prediction interval scale from expanding-origin 1-step residuals (val + test, n=8)
    combined_oos_resids = np.concatenate([
        val_actuals - val_preds[selected_model],
        test_actuals - test_preds[selected_model],
    ])
    resid_std = float(np.std(combined_oos_resids, ddof=1))

    # Stage 3: Final refit on all 20 complete months -> 6-month forecast
    future_months = [next_month(months[-1], i) for i in range(1, HORIZON + 1)]
    forecasts = {name: fn(values, HORIZON) for name, fn in MODELS.items()}
    forecasts["Ensemble_Top2_Val"] = sum(w * forecasts[m] for m, w in w_top2.items())
    forecasts["Ensemble_Top3_Val"] = sum(w * forecasts[m] for m, w in w_top3.items())

    fact_forecast_rows: list[dict] = []
    for ym, val in zip(months, values):
        fact_forecast_rows.append({
            "month_date": f"{ym}-01",
            "year_month": ym,
            "model_name": "Actual",
            "series_type": "Actual",
            "value": round(float(val), 2),
            "lower_80": "",
            "upper_80": "",
            "lower_95": "",
            "upper_95": "",
            "wape_val": "",
            "wape_test": "",
            "mape_test": "",
            "is_selected": 0,
            "ensemble_weight": "",
        })

    all_model_names = list(MODELS.keys()) + ["Ensemble_Top2_Val", "Ensemble_Top3_Val"]
    for i, ym in enumerate(future_months):
        scale = math.sqrt(i + 1)
        for name in all_model_names:
            val = float(forecasts[name][i])
            is_sel = 1 if name == selected_model else 0
            w_val = w_top2.get(name, 0.0) if name in MODELS else 1.0
            fact_forecast_rows.append({
                "month_date": f"{ym}-01",
                "year_month": ym,
                "model_name": name,
                "series_type": "Selected_Forecast" if is_sel else ("Ensemble_Comparison" if name.startswith("Ensemble") else "Model_Forecast"),
                "value": round(val, 2),
                "lower_80": round(max(0.0, val - 1.2816 * resid_std * scale), 2) if is_sel else "",
                "upper_80": round(val + 1.2816 * resid_std * scale, 2) if is_sel else "",
                "lower_95": round(max(0.0, val - 1.96 * resid_std * scale), 2) if is_sel else "",
                "upper_95": round(val + 1.96 * resid_std * scale, 2) if is_sel else "",
                "wape_val": val_metrics[name]["wape_pct"],
                "wape_test": test_metrics[name]["wape_pct"],
                "mape_test": test_metrics[name]["mape_pct"],
                "is_selected": is_sel,
                "ensemble_weight": round(w_val, 4),
            })

    ranked_val = sorted(val_metrics.items(), key=lambda x: x[1]["wape_pct"])
    ranked_test = sorted(test_metrics.items(), key=lambda x: x[1]["wape_pct"])

    metrics = {
        "methodology": "Strict chronological split: validation (2018-01..2018-04) selects model/weights; hold-out test (2018-05..2018-08) evaluates without leakage.",
        "interval_method": "Approximate Gaussian random-walk-scaled intervals (z * s * sqrt(h)) from n=8 rolling-origin 1-step-ahead residuals (val + test).",
        "training_months": months,
        "validation_months": months[val_start:val_end],
        "validation_actuals": [round(float(x), 2) for x in val_actuals],
        "test_months": months[test_start:test_end],
        "test_actuals": [round(float(x), 2) for x in test_actuals],
        "best_single_model_val": best_single,
        "selected_model": selected_model,
        "ensemble_top2_val_weights": {k: round(v, 4) for k, v in w_top2.items()},
        "ensemble_top3_val_weights": {k: round(v, 4) for k, v in w_top3.items()},
        "validation_metrics": dict(ranked_val),
        "test_metrics": dict(ranked_test),
        "validation_predictions": {k: [round(float(x), 2) for x in v] for k, v in val_preds.items()},
        "test_predictions": {k: [round(float(x), 2) for x in v] for k, v in test_preds.items()},
        "residual_std_brl": round(resid_std, 2),
        "residual_sample_size": len(combined_oos_resids),
        "forecast_months": future_months,
        "forecast_selected_brl": [round(float(x), 2) for x in forecasts[selected_model]],
        "forecast_selected_lower80": [round(max(0.0, float(forecasts[selected_model][i]) - 1.2816 * resid_std * math.sqrt(i + 1)), 2) for i in range(HORIZON)],
        "forecast_selected_upper80": [round(float(forecasts[selected_model][i]) + 1.2816 * resid_std * math.sqrt(i + 1), 2) for i in range(HORIZON)],
        "limitations": [
            "Short historical series (20 complete monthly observations, < 2 full seasonal cycles).",
            "Black Friday (2017-11) creates a single structural peak; Seasonal Naive fails during rapid 2017-2018 growth.",
            "Prediction intervals rely on only n=8 rolling-origin 1-step residuals assuming homoscedastic uncorrelated errors.",
            "Forecasts exclude exogenous shocks (marketing spend, logistics strikes, holidays).",
        ],
    }
    return fact_forecast_rows, metrics


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        """
        SELECT d.year_month, ROUND(SUM(i.price), 2) AS gmv
        FROM Fact_Order_Items i
        JOIN Fact_Orders o ON i.order_id = o.order_id
        JOIN Dim_Date d ON o.purchase_date = d.date_key
        WHERE o.order_status = 'delivered'
          AND d.is_complete_month_olist = 1
        GROUP BY d.year_month
        ORDER BY d.year_month
        """
    ).fetchall()

    months = [r[0] for r in rows]
    values = np.array([float(r[1]) for r in rows], dtype=float)
    fact_forecast_rows, metrics = run_benchmark(months, values)

    csv_path = WH_DIR / "Fact_Forecast.csv"
    cols = list(fact_forecast_rows[0].keys())
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(fact_forecast_rows)

    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS Fact_Forecast")
    cur.execute(
        """
        CREATE TABLE Fact_Forecast (
            month_date TEXT,
            year_month TEXT,
            model_name TEXT,
            series_type TEXT,
            value REAL,
            lower_80 REAL,
            upper_80 REAL,
            lower_95 REAL,
            upper_95 REAL,
            wape_val REAL,
            wape_test REAL,
            mape_test REAL,
            is_selected INTEGER,
            ensemble_weight REAL,
            PRIMARY KEY (month_date, model_name)
        )
        """
    )
    cur.executemany(
        f"INSERT INTO Fact_Forecast ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
        [tuple(None if r[c] == "" else r[c] for c in cols) for r in fact_forecast_rows],
    )
    conn.commit()
    conn.close()

    (WH_DIR / "forecast_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Wrote Fact_Forecast.csv ({len(fact_forecast_rows)} rows)")
    print("Selected model (lowest Validation WAPE):", metrics["selected_model"])
    print("Best single model (Validation):", metrics["best_single_model_val"])
    print("Top-2 Val weights:", metrics["ensemble_top2_val_weights"])
    print("Top-3 Val weights:", metrics["ensemble_top3_val_weights"])
    print("Validation WAPE ranking:", {k: v["wape_pct"] for k, v in metrics["validation_metrics"].items()})
    print("Hold-out Test WAPE / MAPE:", {k: (v["wape_pct"], v["mape_pct"]) for k, v in metrics["test_metrics"].items()})
    print("Residual std (n=8 OOS):", metrics["residual_std_brl"])
    print("6-month forecast BRL:", dict(zip(metrics["forecast_months"], metrics["forecast_selected_brl"])))


if __name__ == "__main__":
    main()