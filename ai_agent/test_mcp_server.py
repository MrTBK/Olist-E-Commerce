#!/usr/bin/env python3
"""Smoke & boundary tests for the typed BI warehouse tool layer."""

from __future__ import annotations

import pathlib
import sys

from pydantic import ValidationError

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mcp_server as srv


def main() -> None:
    kpi = srv.get_kpi_summary()
    assert kpi["delivered_orders"] > 90000
    assert kpi["gmv_brl"] > 10_000_000
    print("OK get_kpi_summary:", kpi)

    top_cats = srv.get_revenue_by_dimension(srv.RevenueByDimensionInput(dimension="category", top_n=5))
    assert len(top_cats) == 5
    assert top_cats[0]["revenue_brl"] >= top_cats[1]["revenue_brl"]
    print("OK get_revenue_by_dimension top 1:", top_cats[0])

    # Ensure whitelisted input validation rejects SQL injection or invalid dims
    try:
        srv.RevenueByDimensionInput(dimension="price; DROP TABLE Fact_Orders;--")  # type: ignore[arg-type]
        raise AssertionError("Expected ValidationError for invalid dimension")
    except ValidationError:
        print("OK invalid dimension rejected by Pydantic")

    log_rows = srv.get_logistics_performance(srv.LogisticsDelayInput(group_by="delay_bucket", min_orders=1, top_n=10))
    assert len(log_rows) >= 4
    print("OK get_logistics_performance buckets:", len(log_rows))

    fc = srv.get_forecast_metrics(srv.ForecastLookupInput(model_name="Ensemble_Top3_InvMAPE"))
    assert len(fc) == 6
    print("OK get_forecast_metrics horizon:", len(fc))

    trend = srv.get_monthly_trend()
    assert len(trend) == 20
    print("OK get_monthly_trend months:", len(trend))


if __name__ == "__main__":
    main()
