#!/usr/bin/env python3
"""Typed BI Warehouse Tool Layer following exempleucanfollowifitallowyou.txt.

Exposes Pydantic-validated, parameterized SQLite queries over the Olist star
constellation warehouse. If the optional `mcp` package (FastMCP) is installed,
run this file directly to serve the tools over MCP stdio/SSE.
"""

from __future__ import annotations

import pathlib
import sqlite3
from typing import Literal

from pydantic import BaseModel, Field

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "warehouse" / "olist_dw.sqlite"

DIMENSION_SQL = {
    "macro_category": "p.macro_category_fr",
    "category": "p.category_en",
    "state": "c.customer_state",
    "macro_region": "c.customer_macro_region",
    "rfm_segment": "c.rfm_segment",
    "payment_type": "pt.payment_label_fr",
    "seller_state": "s.seller_state",
}


class RevenueByDimensionInput(BaseModel):
    dimension: Literal[
        "macro_category",
        "category",
        "state",
        "macro_region",
        "rfm_segment",
        "seller_state",
    ] = Field(description="Dimension column to aggregate delivered GMV by")
    year: int | None = Field(default=None, ge=2016, le=2018, description="Optional purchase year filter")
    top_n: int = Field(default=10, ge=1, le=50, description="Maximum number of rows returned")


class LogisticsDelayInput(BaseModel):
    group_by: Literal["state", "macro_region", "delay_bucket"] = Field(
        default="state", description="Grouping level for delivery performance"
    )
    min_orders: int = Field(default=50, ge=1, le=10000, description="Minimum delivered orders filter")
    top_n: int = Field(default=10, ge=1, le=30)


class ForecastLookupInput(BaseModel):
    model_name: Literal[
        "Ensemble_Top3_InvMAPE",
        "Seasonal_Naive",
        "Damped_Holt",
        "Theta",
        "AR1_Drift",
        "Actual",
    ] = Field(default="Ensemble_Top3_InvMAPE")


def _query(sql: str, params: tuple = ()) -> list[dict]:
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_kpi_summary(year: int | None = None) -> dict:
    """Return compact executive KPI summary for delivered orders."""
    where = "WHERE o.order_status = 'delivered'"
    params: tuple = ()
    if year is not None:
        where += " AND d.year = ?"
        params = (year,)
    sql = f"""
        SELECT
            COUNT(DISTINCT o.order_id) AS delivered_orders,
            ROUND(SUM(i.price), 2) AS gmv_brl,
            ROUND(SUM(i.freight_value), 2) AS freight_brl,
            ROUND(SUM(i.price) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS aov_brl,
            ROUND(AVG(CASE WHEN o.is_delivered = 1 THEN o.delivery_days END), 2) AS avg_delivery_days,
            ROUND(100.0 * SUM(CASE WHEN o.is_delivered = 1 THEN o.is_late ELSE 0 END) / NULLIF(SUM(o.is_delivered), 0), 2) AS late_rate_pct
        FROM Fact_Orders o
        JOIN Dim_Date d ON o.purchase_date = d.date_key
        LEFT JOIN (
            SELECT order_id, SUM(price) AS price, SUM(freight_value) AS freight_value
            FROM Fact_Order_Items
            GROUP BY order_id
        ) i ON o.order_id = i.order_id
        {where}
    """
    return _query(sql, params)[0]


def get_revenue_by_dimension(params: RevenueByDimensionInput) -> list[dict]:
    """Return top-N aggregated delivered GMV rows by whitelisted dimension."""
    col = DIMENSION_SQL[params.dimension]
    where = "WHERE o.order_status = 'delivered'"
    args: list = []
    if params.year is not None:
        where += " AND d.year = ?"
        args.append(params.year)
    args.append(params.top_n)
    sql = f"""
        SELECT
            {col} AS dimension,
            ROUND(SUM(i.price), 2) AS revenue_brl,
            ROUND(SUM(i.freight_value), 2) AS freight_brl,
            COUNT(DISTINCT i.order_id) AS orders
        FROM Fact_Order_Items i
        JOIN Fact_Orders o ON i.order_id = o.order_id
        JOIN Dim_Date d ON o.purchase_date = d.date_key
        JOIN Dim_Product p ON i.product_id = p.product_id
        JOIN Dim_Customer c ON i.customer_id = c.customer_id
        JOIN Dim_Seller s ON i.seller_id = s.seller_id
        {where}
        GROUP BY {col}
        ORDER BY revenue_brl DESC
        LIMIT ?
    """
    return _query(sql, tuple(args))


def get_logistics_performance(params: LogisticsDelayInput) -> list[dict]:
    """Return delivery delay rates and average review score grouped by geography or delay bucket."""
    col_map = {
        "state": "c.customer_state",
        "macro_region": "c.customer_macro_region",
        "delay_bucket": "o.delay_bucket",
    }
    col = col_map[params.group_by]
    sql = f"""
        SELECT
            {col} AS group_label,
            COUNT(DISTINCT o.order_id) AS orders,
            ROUND(AVG(o.delivery_days), 2) AS avg_delivery_days,
            ROUND(100.0 * SUM(o.is_late) / COUNT(DISTINCT o.order_id), 2) AS late_rate_pct,
            ROUND(AVG(r.review_score), 2) AS avg_review_score
        FROM Fact_Orders o
        JOIN Dim_Customer c ON o.customer_id = c.customer_id
        LEFT JOIN Fact_Reviews r ON o.order_id = r.order_id
        WHERE o.is_delivered = 1
        GROUP BY {col}
        HAVING COUNT(DISTINCT o.order_id) >= ?
        ORDER BY late_rate_pct DESC
        LIMIT ?
    """
    return _query(sql, (params.min_orders, params.top_n))


def get_forecast_metrics(params: ForecastLookupInput) -> list[dict]:
    """Query precomputed classical ensemble forecasts from Fact_Forecast."""
    sql = """
        SELECT year_month, model_name, series_type, value, lower_80, upper_80, mape_backtest, ensemble_weight
        FROM Fact_Forecast
        WHERE model_name = ?
        ORDER BY year_month
    """
    return _query(sql, (params.model_name,))


def get_monthly_trend(year: int | None = None) -> list[dict]:
    """Return monthly delivered GMV and order volume."""
    where = "WHERE o.order_status = 'delivered' AND d.is_complete_month_olist = 1"
    args: tuple = ()
    if year is not None:
        where += " AND d.year = ?"
        args = (year,)
    sql = f"""
        SELECT
            d.year_month,
            ROUND(SUM(i.price), 2) AS revenue_brl,
            COUNT(DISTINCT o.order_id) AS orders,
            ROUND(100.0 * SUM(CASE WHEN o.is_late = 1 THEN 1 ELSE 0 END) / COUNT(DISTINCT o.order_id), 2) AS late_rate_pct
        FROM Fact_Orders o
        JOIN Dim_Date d ON o.purchase_date = d.date_key
        JOIN (
            SELECT order_id, SUM(price) AS price FROM Fact_Order_Items GROUP BY order_id
        ) i ON o.order_id = i.order_id
        {where}
        GROUP BY d.year_month
        ORDER BY d.year_month
    """
    return _query(sql, args)


def build_fastmcp_server():
    """Optional FastMCP registration when `mcp` SDK is installed."""
    from mcp.server.fastmcp import FastMCP

    server = FastMCP("Olist-BI-Warehouse-Agent")
    server.tool()(get_kpi_summary)
    server.tool()(get_revenue_by_dimension)
    server.tool()(get_logistics_performance)
    server.tool()(get_forecast_metrics)
    server.tool()(get_monthly_trend)
    return server


if __name__ == "__main__":
    srv = build_fastmcp_server()
    srv.run()
