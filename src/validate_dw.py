#!/usr/bin/env python3
"""Verify data warehouse integrity and SQL-vs-CSV KPI reconciliation."""

from __future__ import annotations

import csv
import json
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent.parent
WH_DIR = ROOT / "data" / "warehouse"
DB_PATH = WH_DIR / "olist_dw.sqlite"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # 1. Primary key uniqueness checks
    pk_checks = [
        ("Dim_Date", "date_key"),
        ("Dim_Geography", "zip_code_prefix"),
        ("Dim_Customer", "customer_id"),
        ("Dim_Product", "product_id"),
        ("Dim_Seller", "seller_id"),
        ("Dim_Payment_Type", "payment_type"),
        ("Fact_Orders", "order_id"),
        ("Fact_Order_Items", "order_id || '|' || order_item_id"),
        ("Fact_Payments", "order_id || '|' || payment_sequential"),
        ("Fact_Reviews", "review_id || '|' || order_id"),
        ("Fact_Forecast", "month_date || '|' || model_name"),
    ]
    for tbl, expr in pk_checks:
        total, distinct = cur.execute(f"SELECT COUNT(*), COUNT(DISTINCT {expr}) FROM {tbl}").fetchone()
        assert total == distinct, f"PK violation in {tbl}: {total} rows vs {distinct} distinct"
        print(f"OK PK {tbl}: {total:,} unique")

    # 2. Referential integrity checks (orphan keys)
    fk_checks = [
        ("Fact_Orders", "customer_id", "Dim_Customer", "customer_id"),
        ("Fact_Orders", "purchase_date", "Dim_Date", "date_key"),
        ("Fact_Order_Items", "order_id", "Fact_Orders", "order_id"),
        ("Fact_Order_Items", "product_id", "Dim_Product", "product_id"),
        ("Fact_Order_Items", "seller_id", "Dim_Seller", "seller_id"),
        ("Fact_Payments", "order_id", "Fact_Orders", "order_id"),
        ("Fact_Payments", "payment_type", "Dim_Payment_Type", "payment_type"),
        ("Fact_Reviews", "order_id", "Fact_Orders", "order_id"),
    ]
    for ftbl, fcol, dtbl, dcol in fk_checks:
        orphans = cur.execute(
            f"SELECT COUNT(*) FROM {ftbl} f LEFT JOIN {dtbl} d ON f.{fcol} = d.{dcol} WHERE f.{fcol} IS NOT NULL AND d.{dcol} IS NULL"
        ).fetchone()[0]
        assert orphans == 0, f"Orphan FK {ftbl}.{fcol} -> {dtbl}.{dcol}: {orphans}"
        print(f"OK FK {ftbl}.{fcol} -> {dtbl}.{dcol}: 0 orphans")

    # 3. Independent CSV-vs-SQLite revenue reconciliation (prevent double counting)
    with (WH_DIR / "Fact_Order_Items.csv").open("r", encoding="utf-8", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    csv_gmv_all = round(sum(float(r["price"]) for r in csv_rows), 2)
    csv_freight_all = round(sum(float(r["freight_value"]) for r in csv_rows), 2)
    sql_gmv_all, sql_freight_all = cur.execute(
        "SELECT ROUND(SUM(price), 2), ROUND(SUM(freight_value), 2) FROM Fact_Order_Items"
    ).fetchone()
    assert abs(csv_gmv_all - sql_gmv_all) < 0.01, f"GMV mismatch: {csv_gmv_all} vs {sql_gmv_all}"
    assert abs(csv_freight_all - sql_freight_all) < 0.01, f"Freight mismatch: {csv_freight_all} vs {sql_freight_all}"
    print(f"OK RECON GMV={sql_gmv_all:,.2f} BRL | Freight={sql_freight_all:,.2f} BRL")

    # 4. Snapshot key metrics JSON for report, dashboard, and DAX parity checks
    summary = {}
    summary["orders_total_all"] = cur.execute("SELECT COUNT(*) FROM Fact_Orders").fetchone()[0]
    summary["orders_delivered_status"] = cur.execute("SELECT COUNT(*) FROM Fact_Orders WHERE order_status = 'delivered'").fetchone()[0]
    summary["orders_delivered"] = cur.execute("SELECT COUNT(*) FROM Fact_Orders WHERE is_delivered = 1").fetchone()[0]
    summary["orders_delivered_missing_date"] = summary["orders_delivered_status"] - summary["orders_delivered"]
    summary["orders_canceled"] = cur.execute("SELECT COUNT(*) FROM Fact_Orders WHERE order_status = 'canceled'").fetchone()[0]
    summary["gmv_all_brl"] = sql_gmv_all
    summary["freight_all_brl"] = sql_freight_all
    summary["gov_all_brl"] = round(sql_gmv_all + sql_freight_all, 2)
    gmv_del, fr_del = cur.execute(
        "SELECT ROUND(SUM(price), 2), ROUND(SUM(freight_value), 2) FROM Fact_Order_Items WHERE order_status = 'delivered'"
    ).fetchone()
    summary["gmv_delivered_brl"] = gmv_del
    summary["freight_delivered_brl"] = fr_del
    summary["aov_delivered_brl"] = round(gmv_del / summary["orders_delivered_status"], 2)
    summary["freight_share_pct"] = round(100.0 * fr_del / (gmv_del + fr_del), 2)
    uniq_all = cur.execute("SELECT COUNT(DISTINCT customer_unique_id) FROM Dim_Customer").fetchone()[0]
    uniq_del, rep_del = cur.execute(
        """
        WITH co AS (
            SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS cnt
            FROM Fact_Orders o JOIN Dim_Customer c ON o.customer_id = c.customer_id
            WHERE o.order_status = 'delivered'
            GROUP BY c.customer_unique_id
        )
        SELECT COUNT(*), SUM(CASE WHEN cnt > 1 THEN 1 ELSE 0 END) FROM co
        """
    ).fetchone()
    summary["unique_customers_all"] = uniq_all
    summary["unique_customers_delivered"] = uniq_del
    summary["repeat_customers_delivered"] = rep_del
    summary["repeat_rate_delivered_pct"] = round(100.0 * rep_del / uniq_del, 2)
    avg_del, avg_est, late_pct, avg_delay_late = cur.execute(
        """
        SELECT
            ROUND(AVG(delivery_days), 2),
            ROUND(AVG(estimated_days), 2),
            ROUND(100.0 * SUM(is_late) / COUNT(*), 2),
            ROUND(AVG(CASE WHEN delay_days > 0 THEN delay_days END), 2)
        FROM Fact_Orders WHERE is_delivered = 1
        """
    ).fetchone()
    summary["avg_delivery_days"] = avg_del
    summary["avg_estimated_days"] = avg_est
    summary["late_delivery_rate_pct"] = late_pct
    summary["avg_delay_when_late_days"] = avg_delay_late
    summary["late_orders_count"] = cur.execute("SELECT SUM(is_late) FROM Fact_Orders WHERE is_delivered = 1").fetchone()[0]
    summary["avg_review_score"] = cur.execute("SELECT ROUND(AVG(review_score), 2) FROM Fact_Reviews").fetchone()[0]
    summary["reviews_count"] = cur.execute("SELECT COUNT(*) FROM Fact_Reviews").fetchone()[0]
    summary["sellers_count"] = cur.execute("SELECT COUNT(*) FROM Dim_Seller").fetchone()[0]
    summary["products_count"] = cur.execute("SELECT COUNT(*) FROM Dim_Product").fetchone()[0]
    summary["items_count"] = cur.execute("SELECT COUNT(*) FROM Fact_Order_Items").fetchone()[0]
    summary["payments_total_brl"] = cur.execute("SELECT ROUND(SUM(payment_value), 2) FROM Fact_Payments").fetchone()[0]
    summary["payments_count"] = cur.execute("SELECT COUNT(*) FROM Fact_Payments").fetchone()[0]
    summary["top_state_share_pct"] = cur.execute(
        """
        SELECT ROUND(100.0 * SUM(CASE WHEN c.customer_state = 'SP' THEN i.price ELSE 0 END) / SUM(i.price), 2)
        FROM Fact_Order_Items i JOIN Dim_Customer c ON i.customer_id = c.customer_id
        WHERE i.order_status = 'delivered'
        """
    ).fetchone()[0]

    # YoY Jan-Aug 2018 vs Jan-Aug 2017
    rev_2017_8m, rev_2018_8m = cur.execute(
        """
        SELECT
            ROUND(SUM(CASE WHEN d.year = 2017 AND d.month BETWEEN 1 AND 8 THEN i.price ELSE 0 END), 2),
            ROUND(SUM(CASE WHEN d.year = 2018 AND d.month BETWEEN 1 AND 8 THEN i.price ELSE 0 END), 2)
        FROM Fact_Order_Items i JOIN Dim_Date d ON i.purchase_date = d.date_key
        WHERE i.order_status = 'delivered'
        """
    ).fetchone()
    summary["gmv_2017_jan_aug"] = rev_2017_8m
    summary["gmv_2018_jan_aug"] = rev_2018_8m
    summary["yoy_jan_aug_growth_pct"] = round(100.0 * (rev_2018_8m - rev_2017_8m) / rev_2017_8m, 2)

    (WH_DIR / "kpi_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("OK KPI SUMMARY:", json.dumps(summary, indent=2))
    conn.close()


if __name__ == "__main__":
    main()
