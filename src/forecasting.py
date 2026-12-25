#!/usr/bin/env python3
"""Classical statistical forecasting ensemble for Olist monthly revenue.

Follows the inverse-MAPE top-3 ensemble pattern from exempleucanfollowifitallowyou.txt:
- Models: Seasonal Naive, Damped Holt Trend, Theta Method, AR(1) + Linear Drift
- Rolling-origin backtest across the final 4 complete months (2018-05..2018-08)
- Writes data/warehouse/Fact_Forecast.csv, forecast_metrics.json, and updates SQLite.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import pathlib
import sqlite3

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
WH_DIR = ROOT / "data" / "warehouse"
DB_PATH = WH_DIR / "olist_dw.sqlite"


def forecast_seasonal_naive(y: np.ndarray, h: int, season: int = 12) -> np.ndarray:
    n = len(y)
    out = np.zeros(h)
    for i in range(h):
        if n >= season:
            out[i] = y[(n - season + (i % season))]
        else:
            out[i] = y[-1]
    return out


def forecast_damped_holt(y: np.ndarray, h: int) -> np.ndarray:
    best_sse = float("inf")
    best_params = (0.5, 0.1, 0.9)
    for alpha in (0.2, 0.4, 0.6, 0.8):
        for beta in (0.05, 0.15, 0.3):
            for phi in (0.85, 0.92, 0.98):
                level = y[0]
                trend = (y[min(2, len(y) - 1)] - y[0]) / max(1, min(2, len(y) - 1))
                sse = 0.0
                for t in range(1, len(y)):
                    pred = level + phi * trend
                    err = y[t] - pred
                    sse += err * err
                    new_level = alpha * y[t] + (1.0 - alpha) * pred
                    new_trend = beta * (new_level - level) + (1.0 - beta) * phi * trend
                    level, trend = new_level, new_trend
                if sse < best_sse:
                    best_sse = sse
                    best_params = (alpha, beta, phi)
    alpha, beta, phi = best_params
    level = y[0]
    trend = (y[min(2, len(y) - 1)] - y[0]) / max(1, min(2, len(y) - 1))
    for t in range(1, len(y)):
        pred = level + phi * trend
        new_level = alpha * y[t] + (1.0 - alpha) * pred
        new_trend = beta * (new_level - level) + (1.0 - beta) * phi * trend
        level, trend = new_level, new_trend
    out = np.zeros(h)
    damp_sum = 0.0
    for i in range(1, h + 1):
        damp_sum += phi ** i
        out[i - 1] = max(0.0, level + damp_sum * trend)
    return out


def forecast_theta(y: np.ndarray, h: int, alpha: float = 0.5) -> np.ndarray:
    """Classic Assimakopoulos-Nikolopoulos Theta(0, 2) forecast."""
    n = len(y)
    t = np.arange(n, dtype=float)
    slope, intercept = np.polyfit(t, y, 1)
    # Theta=2 line: 2*y - (intercept + slope*t)
    y2 = 2.0 * y - (intercept + slope * t)
    level = y2[0]
    for i in range(1, n):
        level = alpha * y2[i] + (1.0 - alpha) * level
    out = np.zeros(h)
    for i in range(1, h + 1):
        theta0 = intercept + slope * (n - 1 + i)
        theta2 = level
        out[i - 1] = max(0.0, 0.5 * (theta0 + theta2))
    return out


def forecast_ar1_drift(y: np.ndarray, h: int) -> np.ndarray:
    n = len(y)
    if n < 5:
        return np.repeat(y[-1], h)
    # Fit AR(1) on detrended series
    t = np.arange(n, dtype=float)
    slope, intercept = np.polyfit(t, y, 1)
    resid = y - (intercept + slope * t)
    x_lag = resid[:-1]
    x_cur = resid[1:]
    denom = float(np.dot(x_lag, x_lag))
    ar1 = float(np.dot(x_lag, x_cur) / denom) if denom > 1e-9 else 0.0
    ar1 = max(-0.85, min(0.85, ar1))
    last_r = resid[-1]
    out = np.zeros(h)
    for i in range(1, h + 1):
        last_r = ar1 * last_r
        out[i - 1] = max(0.0, intercept + slope * (n - 1 + i) + last_r)
    return out


MODELS = {
    "Seasonal_Naive": forecast_seasonal_naive,
    "Damped_Holt": forecast_damped_holt,
    "Theta": forecast_theta,
    "AR1_Drift": forecast_ar1_drift,
}


def next_month(ym: str, offset: int) -> str:
    y, m = int(ym[:4]), int(ym[5:7])
    total = (y * 12 + (m - 1)) + offset
    return f"{total // 12:04d}-{(total % 12) + 1:02d}"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        """
        SELECT d.year_month, ROUND(SUM(i.price), 2) AS gmv, COUNT(DISTINCT o.order_id) AS orders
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
    n = len(values)
    assert n >= 16, f"Expected >= 16 complete months, got {n}"

    # Rolling-origin 1-step-ahead backtest across the final 4 complete months
    bt_steps = 4
    bt_start = n - bt_steps
    bt_errors: dict[str, list[float]] = {name: [] for name in MODELS}
    bt_abs_pct: dict[str, list[float]] = {name: [] for name in MODELS}
    bt_preds: dict[str, list[float]] = {name: [] for name in MODELS}

    for k in range(bt_start, n):
        train = values[:k]
        actual = values[k]
        for name, fn in MODELS.items():
            pred = float(fn(train, 1)[0])
            bt_preds[name].append(round(pred, 2))
            bt_errors[name].append(actual - pred)
            bt_abs_pct[name].append(abs(actual - pred) / actual * 100.0 if actual > 0 else 0.0)

    mapes = {name: float(np.mean(bt_abs_pct[name])) for name in MODELS}
    ranked = sorted(mapes.items(), key=lambda x: x[1])
    top3 = ranked[:3]
    inv_sum = sum(1.0 / max(m, 1e-6) for _, m in top3)
    weights = {name: (1.0 / max(m, 1e-6)) / inv_sum for name, m in top3}

    # Ensemble backtest residual std (for prediction intervals)
    ens_resids = []
    for j in range(bt_steps):
        actual = values[bt_start + j]
        ens_p = sum(weights[name] * bt_preds[name][j] for name, _ in top3)
        ens_resids.append(actual - ens_p)
    resid_std = float(np.std(ens_resids, ddof=1)) if len(ens_resids) > 1 else float(np.std(values)) * 0.1
    # Guard against unrealistically narrow interval on small backtest window
    resid_std = max(resid_std, float(np.mean(values[-6:])) * 0.05)

    # Generate 6-month forecast
    horizon = 6
    last_ym = months[-1]
    future_months = [next_month(last_ym, i) for i in range(1, horizon + 1)]
    model_forecasts = {name: fn(values, horizon) for name, fn in MODELS.items()}
    ens_forecast = np.zeros(horizon)
    for name, w in weights.items():
        ens_forecast += w * model_forecasts[name]

    fact_forecast_rows: list[dict] = []
    # Actual rows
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
            "mape_backtest": "",
            "ensemble_weight": "",
        })

    # Individual model forecasts + ensemble forecast
    for i, ym in enumerate(future_months):
        scale = math.sqrt(i + 1)
        for name in MODELS:
            w = weights.get(name, 0.0)
            fact_forecast_rows.append({
                "month_date": f"{ym}-01",
                "year_month": ym,
                "model_name": name,
                "series_type": "Model_Forecast",
                "value": round(float(model_forecasts[name][i]), 2),
                "lower_80": "",
                "upper_80": "",
                "lower_95": "",
                "upper_95": "",
                "mape_backtest": round(mapes[name], 2),
                "ensemble_weight": round(w, 4),
            })
        val = float(ens_forecast[i])
        fact_forecast_rows.append({
            "month_date": f"{ym}-01",
            "year_month": ym,
            "model_name": "Ensemble_Top3_InvMAPE",
            "series_type": "Ensemble_Forecast",
            "value": round(val, 2),
            "lower_80": round(max(0.0, val - 1.2816 * resid_std * scale), 2),
            "upper_80": round(val + 1.2816 * resid_std * scale, 2),
            "lower_95": round(max(0.0, val - 1.96 * resid_std * scale), 2),
            "upper_95": round(val + 1.96 * resid_std * scale, 2),
            "mape_backtest": round(float(np.mean([abs(e) / values[bt_start + j] * 100 for j, e in enumerate(ens_resids)])), 2),
            "ensemble_weight": 1.0,
        })

    # Write CSV
    csv_path = WH_DIR / "Fact_Forecast.csv"
    cols = list(fact_forecast_rows[0].keys())
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(fact_forecast_rows)

    # Save to SQLite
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
            mape_backtest REAL,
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

    metrics = {
        "training_months": months,
        "backtest_months": months[bt_start:],
        "backtest_actuals": [round(float(x), 2) for x in values[bt_start:]],
        "model_mape_pct": {k: round(v, 2) for k, v in ranked},
        "top3_weights": {k: round(v, 4) for k, v in weights.items()},
        "ensemble_backtest_mape_pct": round(
            float(np.mean([abs(e) / values[bt_start + j] * 100 for j, e in enumerate(ens_resids)])), 2
        ),
        "residual_std_brl": round(resid_std, 2),
        "forecast_months": future_months,
        "forecast_ensemble_brl": [round(float(x), 2) for x in ens_forecast],
    }
    (WH_DIR / "forecast_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Wrote Fact_Forecast.csv ({len(fact_forecast_rows)} rows)")
    print("Model MAPE ranking:", metrics["model_mape_pct"])
    print("Top-3 inverse-MAPE weights:", metrics["top3_weights"])
    print("Ensemble backtest MAPE (%):", metrics["ensemble_backtest_mape_pct"])
    print("6-month forecast BRL:", dict(zip(future_months, metrics["forecast_ensemble_brl"])))


if __name__ == "__main__":
    main()
