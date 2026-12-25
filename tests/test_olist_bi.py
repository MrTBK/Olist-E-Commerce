#!/usr/bin/env python3
"""Unified automated QA test suite for Olist E-Commerce BI."""

from __future__ import annotations

import csv
import json
import math
import pathlib
import re
import sqlite3
import sys
import unittest
from decimal import Decimal

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
WH_DIR = ROOT / "data" / "warehouse"
DB_PATH = WH_DIR / "olist_dw.sqlite"

sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "ai_agent"))

import forecasting as fc_mod
import mcp_server as srv


class TestOlistBI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        cls.dq = json.loads((WH_DIR / "data_quality_report.json").read_text(encoding="utf-8"))
        cls.kpi = json.loads((WH_DIR / "kpi_summary.json").read_text(encoding="utf-8"))
        cls.fc = json.loads((WH_DIR / "forecast_metrics.json").read_text(encoding="utf-8"))
        cls.dash = json.loads((ROOT / "dashboard" / "data" / "olist_dashboard_data.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.conn.close()

    def test_raw_source_row_count(self) -> None:
        total = 0
        for fname in self.dq["sources"]:
            with (RAW_DIR / fname).open("r", encoding="utf-8-sig", newline="") as f:
                cnt = sum(1 for _ in csv.DictReader(f))
            self.assertEqual(cnt, self.dq["sources"][fname]["raw_rows"], fname)
            total += cnt
        self.assertEqual(total, 1_550_922)

    def test_decimal_revenue_reconciliation_raw_vs_sqlite(self) -> None:
        with (RAW_DIR / "olist_orders_dataset.csv").open("r", encoding="utf-8-sig", newline="") as f:
            ord_status = {r["order_id"]: r["order_status"] for r in csv.DictReader(f)}
        raw_p_del = Decimal("0")
        raw_f_del = Decimal("0")
        with (RAW_DIR / "olist_order_items_dataset.csv").open("r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if ord_status[r["order_id"]] == "delivered":
                    raw_p_del += Decimal(r["price"])
                    raw_f_del += Decimal(r["freight_value"])
        sql_p, sql_f = self.conn.execute(
            "SELECT ROUND(SUM(price), 2), ROUND(SUM(freight_value), 2) FROM Fact_Order_Items WHERE order_status = 'delivered'"
        ).fetchone()
        self.assertLessEqual(abs(float(raw_p_del) - sql_p), 0.01)
        self.assertLessEqual(abs(float(raw_f_del) - sql_f), 0.01)
        self.assertEqual(sql_p, 13221498.11)
        self.assertEqual(sql_f, 2202965.54)

    def test_warehouse_pk_and_fk_integrity(self) -> None:
        pks = [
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
        for tbl, expr in pks:
            n, d = self.conn.execute(f"SELECT COUNT(*), COUNT(DISTINCT {expr}) FROM {tbl}").fetchone()
            self.assertEqual(n, d, f"PK dupes in {tbl}")

        fks = [
            ("Fact_Orders", "customer_id", "Dim_Customer", "customer_id"),
            ("Fact_Orders", "purchase_date", "Dim_Date", "date_key"),
            ("Fact_Order_Items", "order_id", "Fact_Orders", "order_id"),
            ("Fact_Order_Items", "product_id", "Dim_Product", "product_id"),
            ("Fact_Order_Items", "seller_id", "Dim_Seller", "seller_id"),
            ("Fact_Payments", "order_id", "Fact_Orders", "order_id"),
            ("Fact_Payments", "payment_type", "Dim_Payment_Type", "payment_type"),
            ("Fact_Reviews", "order_id", "Fact_Orders", "order_id"),
            ("Fact_Forecast", "month_date", "Dim_Date", "date_key"),
        ]
        for ft, fc, dt, dc in fks:
            orph = self.conn.execute(
                f"SELECT COUNT(*) FROM {ft} f LEFT JOIN {dt} d ON f.{fc} = d.{dc} WHERE f.{fc} IS NOT NULL AND d.{dc} IS NULL"
            ).fetchone()[0]
            self.assertEqual(orph, 0, f"Orphans in {ft}.{fc}")

    def test_no_negative_durations_in_warehouse(self) -> None:
        neg_del = self.conn.execute("SELECT COUNT(*) FROM Fact_Orders WHERE delivery_days < 0").fetchone()[0]
        neg_car = self.conn.execute("SELECT COUNT(*) FROM Fact_Orders WHERE carrier_handoff_days < 0").fetchone()[0]
        self.assertEqual(neg_del, 0)
        self.assertEqual(neg_car, 0)
        self.assertEqual(self.dq["anomalies"]["orders_negative_carrier_handoff_nulled"], 1334)

    def test_validation_sql_query1_has_no_fanout(self) -> None:
        sql_text = (ROOT / "sql" / "validation_queries.sql").read_text(encoding="utf-8")
        first_query = sql_text.split(";")[0]
        row = self.conn.execute(first_query).fetchone()
        self.assertEqual(row[0], 99441)
        self.assertEqual(row[1], 96478)
        self.assertEqual(row[2], 96470)
        self.assertEqual(row[4], 13221498.11)

    def test_forecasting_leakage_free_and_deterministic(self) -> None:
        val_m = self.fc["validation_months"]
        test_m = self.fc["test_months"]
        fc_m = self.fc["forecast_months"]
        self.assertLess(max(val_m), min(test_m))
        self.assertLess(max(test_m), min(fc_m))

        best_val = min(self.fc["validation_metrics"].items(), key=lambda x: x[1]["wape_pct"])[0]
        self.assertEqual(self.fc["selected_model"], best_val)

        # Deterministic rerun check on synthetic slice
        rows = self.conn.execute(
            """
            SELECT d.year_month, ROUND(SUM(i.price), 2)
            FROM Fact_Order_Items i JOIN Fact_Orders o ON i.order_id = o.order_id
            JOIN Dim_Date d ON o.purchase_date = d.date_key
            WHERE o.order_status = 'delivered' AND d.is_complete_month_olist = 1
            GROUP BY d.year_month ORDER BY d.year_month
            """
        ).fetchall()
        m_list = [r[0] for r in rows]
        v_arr = np.array([float(r[1]) for r in rows])
        _, m1 = fc_mod.run_benchmark(m_list, v_arr)
        _, m2 = fc_mod.run_benchmark(m_list, v_arr)
        self.assertEqual(m1["forecast_selected_brl"], m2["forecast_selected_brl"])

        # Zero-actual safety check
        zero_res = fc_mod.compute_metrics(np.array([0.0, 100.0]), np.array([10.0, 90.0]))
        self.assertEqual(zero_res["mape_zero_actuals_skipped"], 1)
        self.assertTrue(math.isfinite(zero_res["mape_pct"]))
        self.assertEqual(zero_res["mape_pct"], 10.0)

    def test_mcp_tools_readonly_and_zero_fanout(self) -> None:
        kpi = srv.get_kpi_summary()
        self.assertEqual(kpi["delivered_orders"], 96478)
        self.assertEqual(kpi["gmv_brl"], 13221498.11)

        reg = srv.get_logistics_performance(srv.LogisticsDelayInput(group_by="macro_region", min_orders=50, top_n=10))
        self.assertEqual(sum(r["orders"] for r in reg), 96470)

        rep = srv.get_repeat_customer_metrics()
        self.assertEqual(rep["repeat_customers_delivered"], 2801)
        self.assertEqual(rep["unique_customers_delivered"], 93358)

        with self.assertRaises(sqlite3.OperationalError):
            srv._query("CREATE TABLE should_fail (x INT)")

    def test_dax_catalog_matches_tmdl_and_no_stale_forecast_refs(self) -> None:
        dax_txt = (ROOT / "powerbi" / "dax" / "olist_measures.dax").read_text(encoding="utf-8")
        tmdl_txt = (ROOT / "powerbi" / "Olist_BI.SemanticModel" / "definition" / "tables" / "_Measures.tmdl").read_text(encoding="utf-8")
        dax_names = set(re.findall(r"^([A-Za-z0-9 %()-]+?)\s*=", dax_txt, re.M))
        tmdl_names = set(re.findall(r"^\tmeasure '([^']+)' =", tmdl_txt, re.M))
        self.assertEqual(dax_names, tmdl_names)
        self.assertEqual(len(tmdl_names), 47)
        self.assertNotIn("Ensemble_Top3_InvMAPE", tmdl_txt)
        self.assertNotIn("mape_backtest", tmdl_txt)

    def test_dashboard_parity_and_tabs(self) -> None:
        self.assertEqual(self.dash["kpi"]["gmv_delivered_brl"], self.kpi["gmv_delivered_brl"])
        self.assertEqual(self.dash["quality"]["total_source_rows"], 1_550_922)
        html = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
        for tab_id in ("exec", "cust", "prod", "log", "fc", "dq"):
            self.assertIn(f'data-tab="{tab_id}"', html)
            self.assertIn(f'id="panel-{tab_id}"', html)


if __name__ == "__main__":
    unittest.main()
