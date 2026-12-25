#!/usr/bin/env python3
"""Comprehensive verification tests for the typed read-only BI warehouse tool layer."""

from __future__ import annotations

import pathlib
import sys

from pydantic import ValidationError

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mcp_server as srv


def main() -> None:
    # Q1: Total delivered revenue
    kpi = srv.get_kpi_summary()
    assert kpi["delivered_orders"] == 96478, kpi
    assert kpi["delivered_with_date"] == 96470, kpi
    assert kpi["gmv_brl"] == 13221498.11, kpi
    assert kpi["late_rate_pct"] == 6.77, kpi
    print("OK Q1 get_kpi_summary:", kpi)

    # Q2: Top revenue category
    top_cats = srv.get_revenue_by_dimension(srv.RevenueByDimensionInput(dimension="category", top_n=5))
    assert len(top_cats) == 5 and top_cats[0]["dimension"] == "health_beauty", top_cats[0]
    print("OK Q2 top category:", top_cats[0])

    # Q3: Region with highest late delivery rate (verify zero fan-out!)
    reg_log = srv.get_logistics_performance(srv.LogisticsDelayInput(group_by="macro_region", min_orders=50, top_n=5))
    assert sum(r["orders"] for r in reg_log) == 96470, f"Fan-out detected! sum={sum(r['orders'] for r in reg_log)}"
    print("OK Q3 worst region (zero fan-out):", reg_log[0])

    # Q4: Repeat customer rate
    rep = srv.get_repeat_customer_metrics()
    assert rep["unique_customers_delivered"] == 93358, rep
    assert rep["repeat_customers_delivered"] == 2801, rep
    assert rep["repeat_rate_pct"] == 3.0, rep
    print("OK Q4 repeat customer rate:", rep)

    # Q5: Compare 2017 vs 2018 (equivalent Jan-Aug via monthly trend)
    m17 = [r for r in srv.get_monthly_trend(2017) if r["year_month"] <= "2017-08"]
    m18 = srv.get_monthly_trend(2018)
    s17 = round(sum(r["revenue_brl"] for r in m17), 2)
    s18 = round(sum(r["revenue_brl"] for r in m18), 2)
    assert s17 == 2993456.13 and s18 == 7218125.12, (s17, s18)
    print(f"OK Q5 Jan-Aug YoY: 2017={s17:,.2f} vs 2018={s18:,.2f} (+{(s18-s17)/s17*100:.2f}%)")

    # Q6: Weakest seller delivery performance
    sellers = srv.get_seller_performance(srv.SellerPerformanceInput(min_orders=50, sort_by="late_rate_desc", top_n=5))
    assert len(sellers) == 5 and sellers[0]["late_rate_pct"] >= sellers[-1]["late_rate_pct"]
    print("OK Q6 weakest seller:", sellers[0])

    # Q7: Next 3 months forecast (strict Validation winner)
    fc = srv.get_forecast_metrics(srv.ForecastLookupInput(model_name="Ensemble_Top3_Val"))
    assert len(fc) == 6
    print("OK Q7 next 3 months forecast:", [(r["year_month"], r["value"]) for r in fc[:3]])

    # Boundary & injection tests
    for bad_dim in ("price; DROP TABLE Fact_Orders;--", "payment_type", "unknown"):
        try:
            srv.RevenueByDimensionInput(dimension=bad_dim)  # type: ignore[arg-type]
            raise AssertionError(f"Expected ValidationError for {bad_dim}")
        except ValidationError:
            pass
    for bad_year in (2015, 2025):
        try:
            srv.get_kpi_summary(bad_year)
            raise AssertionError(f"Expected ValidationError for year={bad_year}")
        except ValidationError:
            pass
    print("OK input validation rejects SQL injection & out-of-range years")

    dq = srv.get_data_quality_summary()
    assert dq["total_source_rows"] == 1550922, dq["total_source_rows"]
    assert dq["warehouse_row_counts"]["Fact_Orders"] == 99441
    print("OK get_data_quality_summary source rows:", dq["total_source_rows"])


if __name__ == "__main__":
    main()
