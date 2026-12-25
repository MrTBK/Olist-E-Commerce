#!/usr/bin/env python3
"""Typed BI Warehouse Tool Layer for Olist E-Commerce BI.

Exposes Pydantic-validated, read-only, parameterized SQLite queries over the
Olist fact constellation warehouse without fact-to-fact join fan-out.
If the optional `mcp` package (FastMCP) is installed, run directly to serve
over MCP stdio/SSE.
"""

from __future__ import annotations

import json
import pathlib
import sqlite3
from typing import Literal

from pydantic import BaseModel, Field

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "warehouse" / "olist_dw.sqlite"
DQ_PATH = ROOT / "data" / "warehouse" / "data_quality_report.json"

DIMENSION_SQL = {
    "macro_category": "p.macro_category_fr",
    "category": "p.category_en",
    "state": "c.customer_state",
    "macro_region": "c.customer_macro_region",
    "rfm_segment": "c.rfm_segment",
    "seller_state": "s.seller_state",
}


class YearFilterInput(BaseModel):
    year: int | None = Field(default=None, ge=2016, le=2018, description="Optional purchase year filter")


class RevenueByDimensionInput(BaseModel):
    dimension: Literal[
        "macro_category",
        "category",
        "state",
        "macro_region",
        "rfm_segment",
        "seller_state",
    ] = Field(description="Dimension column to aggregate delivered product revenue by")
    year: int | None = Field(default=None, ge=2016, le=2018, description="Optional purchase year filter")
    top_n: int = Field(default=10, ge=1, le=50, description="Maximum number of rows returned")


class LogisticsDelayInput(BaseModel):
    group_by: Literal["state", "macro_region", "delay_bucket"] = Field(
        default="state", description="Grouping level for delivery performance"
    )
    min_orders: int = Field(default=50, ge=1, le=10000, description="Minimum delivered orders filter")
    top_n: int = Field(default=10, ge=1, le=30)


class SellerPerformanceInput(BaseModel):
    min_orders: int = Field(default=50, ge=1, le=5000, description="Minimum delivered orders per seller")
    sort_by: Literal["late_rate_desc", "revenue_desc", "review_asc"] = Field(default="late_rate_desc")
    top_n: int = Field(default=10, ge=1, le=30)


class ForecastLookupInput(BaseModel):
    model_name: Literal[
        "Naive",
        "Seasonal_Naive",
        "Moving_Avg_3",
        "SES",
        "Holt",
        "Damped_Holt",
        "Theta",
        "AR1_Drift",
        "Ensemble_Top2_Val",
        "Ensemble_Top3_Val",
        "Actual",
    ] = Field(default="Ensemble_Top3_Val")


def _query(sql: str, params: tuple = ()) -> list[dict]:
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def _validate_year(year: int | None) -> int | None:
    return YearFilterInput(year=year).year


def get_kpi_summary(year: int | None = None) -> dict:
    """Return compact executive KPI summary for delivered orders (no fan-out)."""
    yr = _validate_year(year)
    where = "WHERE o.order_status = 'delivered'"
    params: tuple = ()
    if yr is not None:
        where += " AND d.year = ?"
        params = (yr,)
    sql = f"""
        SELECT
            COUNT(DISTINCT o.order_id) AS delivered_orders,
            SUM(o.is_delivered) AS delivered_with_date,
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


def get_repeat_customer_metrics() -> dict:
    """Return unique customers, repeat customers, and repeat rate using customer_unique_id."""
    sql = """
        WITH co AS (
            SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS ord_cnt
            FROM Fact_Orders o
            JOIN Dim_Customer c ON o.customer_id = c.customer_id
            WHERE o.order_status = 'delivered'
            GROUP BY c.customer_unique_id
        )
        SELECT
            COUNT(*) AS unique_customers_delivered,
            SUM(CASE WHEN ord_cnt > 1 THEN 1 ELSE 0 END) AS repeat_customers_delivered,
            ROUND(100.0 * SUM(CASE WHEN ord_cnt > 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS repeat_rate_pct
        FROM co
    """
    return _query(sql)[0]


def get_revenue_by_dimension(params: RevenueByDimensionInput) -> list[dict]:
    """Return top-N aggregated delivered product revenue rows by whitelisted dimension."""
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
    """Return delivery delay rates and average review score with pre-aggregated reviews (zero fan-out)."""
    col_map = {
        "state": "c.customer_state",
        "macro_region": "c.customer_macro_region",
        "delay_bucket": "o.delay_bucket",
    }
    col = col_map[params.group_by]
    sql = f"""
        WITH order_reviews AS (
            SELECT order_id, AVG(review_score) AS order_review_score
            FROM Fact_Reviews
            GROUP BY order_id
        )
        SELECT
            {col} AS group_label,
            COUNT(*) AS orders,
            ROUND(AVG(o.delivery_days), 2) AS avg_delivery_days,
            ROUND(100.0 * SUM(o.is_late) / NULLIF(COUNT(*), 0), 2) AS late_rate_pct,
            ROUND(AVG(r.order_review_score), 2) AS avg_review_score
        FROM Fact_Orders o
        JOIN Dim_Customer c ON o.customer_id = c.customer_id
        LEFT JOIN order_reviews r ON o.order_id = r.order_id
        WHERE o.is_delivered = 1
        GROUP BY {col}
        HAVING COUNT(*) >= ?
        ORDER BY late_rate_pct DESC
        LIMIT ?
    """
    return _query(sql, (params.min_orders, params.top_n))


def get_seller_performance(params: SellerPerformanceInput) -> list[dict]:
    """Return seller-level delivered revenue, late delivery rate, and avg review score (zero fan-out)."""
    order_clause = {
        "late_rate_desc": "late_rate_pct DESC, delivered_orders DESC",
        "revenue_desc": "revenue_brl DESC",
        "review_asc": "avg_review_score ASC, delivered_orders DESC",
    }[params.sort_by]
    sql = f"""
        WITH seller_orders AS (
            SELECT
                i.seller_id,
                i.order_id,
                SUM(i.price) AS order_rev
            FROM Fact_Order_Items i
            WHERE i.order_status = 'delivered'
            GROUP BY i.seller_id, i.order_id
        ),
        order_reviews AS (
            SELECT order_id, AVG(review_score) AS order_review_score
            FROM Fact_Reviews
            GROUP BY order_id
        )
        SELECT
            SUBSTR(so.seller_id, 1, 8) AS seller_id_prefix,
            s.seller_city,
            s.seller_state,
            COUNT(*) AS delivered_orders,
            ROUND(SUM(so.order_rev), 2) AS revenue_brl,
            ROUND(100.0 * SUM(CASE WHEN o.is_delivered = 1 THEN o.is_late ELSE 0 END) / NULLIF(SUM(o.is_delivered), 0), 2) AS late_rate_pct,
            ROUND(AVG(r.order_review_score), 2) AS avg_review_score
        FROM seller_orders so
        JOIN Fact_Orders o ON so.order_id = o.order_id
        JOIN Dim_Seller s ON so.seller_id = s.seller_id
        LEFT JOIN order_reviews r ON so.order_id = r.order_id
        GROUP BY so.seller_id, s.seller_city, s.seller_state
        HAVING COUNT(*) >= ?
        ORDER BY {order_clause}
        LIMIT ?
    """
    return _query(sql, (params.min_orders, params.top_n))


def get_forecast_metrics(params: ForecastLookupInput) -> list[dict]:
    """Query leakage-free benchmark forecasts from Fact_Forecast."""
    sql = """
        SELECT year_month, model_name, series_type, value, lower_80, upper_80, wape_val, wape_test, mape_test, is_selected, ensemble_weight
        FROM Fact_Forecast
        WHERE model_name = ?
        ORDER BY year_month
    """
    return _query(sql, (params.model_name,))


def get_monthly_trend(year: int | None = None) -> list[dict]:
    """Return monthly delivered product revenue, order count, and late rate (complete months)."""
    yr = _validate_year(year)
    where = "WHERE o.order_status = 'delivered' AND d.is_complete_month_olist = 1"
    args: tuple = ()
    if yr is not None:
        where += " AND d.year = ?"
        args = (yr,)
    sql = f"""
        SELECT
            d.year_month,
            ROUND(SUM(i.price), 2) AS revenue_brl,
            COUNT(DISTINCT o.order_id) AS orders,
            ROUND(100.0 * SUM(CASE WHEN o.is_delivered = 1 THEN o.is_late ELSE 0 END) / NULLIF(SUM(o.is_delivered), 0), 2) AS late_rate_pct
        FROM Fact_Orders o
        JOIN Dim_Date d ON o.purchase_date = d.date_key
        LEFT JOIN (
            SELECT order_id, SUM(price) AS price FROM Fact_Order_Items GROUP BY order_id
        ) i ON o.order_id = i.order_id
        {where}
        GROUP BY d.year_month
        ORDER BY d.year_month
    """
    return _query(sql, args)


def get_data_quality_summary() -> dict:
    """Return source-to-warehouse data quality summary from data_quality_report.json and live SQLite."""
    dq = json.loads(DQ_PATH.read_text(encoding="utf-8"))
    source_rows = sum(v["raw_rows"] for v in dq["sources"].values())
    counts = {
        tbl: _query(f"SELECT COUNT(*) AS n FROM {tbl}")[0]["n"]
        for tbl in dq["warehouse_tables"]
    }
    return {
        "total_source_rows": source_rows,
        "warehouse_row_counts": counts,
        "anomalies": dq["anomalies"],
        "order_status_distribution": dq["transformations"]["order_status_distribution"],
    }


def build_fastmcp_server():
    """Optional FastMCP registration when `mcp` SDK is installed."""
    from mcp.server.fastmcp import FastMCP

    server = FastMCP("Olist-BI-Warehouse-Agent")
    server.tool()(get_kpi_summary)
    server.tool()(get_repeat_customer_metrics)
    server.tool()(get_revenue_by_dimension)
    server.tool()(get_logistics_performance)
    server.tool()(get_seller_performance)
    server.tool()(get_forecast_metrics)
    server.tool()(get_monthly_trend)
    server.tool()(get_data_quality_summary)
    return server


if __name__ == "__main__":
    srv = build_fastmcp_server()
    srv.run()
