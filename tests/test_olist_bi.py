#!/usr/bin/env python3
"""Checks for the simplified Olist Power BI project."""

from __future__ import annotations

import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PBI_DIR = ROOT / "powerbi"
RAW_DIR = ROOT / "data" / "raw"
FIG_DIR = ROOT / "assets" / "figures"

sys.path.insert(0, str(ROOT / "src"))
import generate_charts as gc


class TestOlistSimpleProject(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.summary = gc.load_data()

    def test_raw_csv_count_and_rows(self) -> None:
        csvs = sorted(p.name for p in RAW_DIR.glob("*.csv"))
        self.assertEqual(len(csvs), 9)
        self.assertEqual(self.summary["total_raw_rows"], 1_550_922)

    def test_core_kpis_match_raw_data(self) -> None:
        self.assertEqual(self.summary["total_orders_all"], 99_441)
        self.assertEqual(self.summary["delivered_orders"], 96_478)
        self.assertEqual(self.summary["delivered_missing_date"], 8)
        self.assertEqual(self.summary["revenue_brl"], 13_221_498.11)
        self.assertEqual(self.summary["freight_brl"], 2_202_965.54)
        self.assertEqual(self.summary["unique_customers"], 93_358)
        self.assertEqual(self.summary["late_orders"], 6_534)
        self.assertEqual(self.summary["late_rate_pct"], 6.77)
        self.assertEqual(self.summary["avg_review_score"], 4.09)

    def test_extras_removed(self) -> None:
        for rel in [
            "ai_agent",
            "dashboard",
            "sql",
            "data/warehouse",
            "src/forecasting.py",
            "src/etl_pipeline.py",
            "docs/Rapport_Projet_Power_BI_Olist.docx",
            "powerbi/Olist_BI.Report/definition/pages/pg05Forecast",
            "powerbi/Olist_BI.SemanticModel/definition/tables/Fact_Forecast.tmdl",
            "powerbi/Olist_BI.SemanticModel/definition/tables/Dim_Geography.tmdl",
        ]:
            self.assertFalse((ROOT / rel).exists(), f"Extra still exists: {rel}")

    def test_pbip_model_structure(self) -> None:
        pbip = json.loads((PBI_DIR / "Olist_BI.pbip").read_text(encoding="utf-8"))
        self.assertEqual(pbip["artifacts"][0]["report"]["path"], "Olist_BI.Report")

        expr = (PBI_DIR / "Olist_BI.SemanticModel" / "definition" / "expressions.tmdl").read_text(encoding="utf-8")
        self.assertIn("data\\raw", expr)

        tables = sorted(p.stem for p in (PBI_DIR / "Olist_BI.SemanticModel" / "definition" / "tables").glob("*.tmdl"))
        self.assertEqual(len(tables), 10)  # 5 dims + 4 facts + _Measures

        pq_files = sorted(p.stem for p in (PBI_DIR / "power_query").glob("*.pq"))
        self.assertEqual(len(pq_files), 9)

        measures_tmdl = (PBI_DIR / "Olist_BI.SemanticModel" / "definition" / "tables" / "_Measures.tmdl").read_text(encoding="utf-8")
        self.assertEqual(measures_tmdl.count("\tmeasure '"), 18)

        rels_tmdl = (PBI_DIR / "Olist_BI.SemanticModel" / "definition" / "relationships.tmdl").read_text(encoding="utf-8")
        self.assertEqual(rels_tmdl.count("relationship "), 8)

    def test_pbir_pages_and_valid_json(self) -> None:
        pages_meta = json.loads((PBI_DIR / "Olist_BI.Report" / "definition" / "pages" / "pages.json").read_text(encoding="utf-8"))
        self.assertEqual(len(pages_meta["pageOrder"]), 4)
        for jpath in (PBI_DIR / "Olist_BI.Report").rglob("*.json"):
            json.loads(jpath.read_text(encoding="utf-8"))

        # Ensure every visual references an existing measure or column in TMDL
        tables_dir = PBI_DIR / "Olist_BI.SemanticModel" / "definition" / "tables"
        valid_fields: dict[str, set[str]] = {}
        for tfile in tables_dir.glob("*.tmdl"):
            tname = tfile.stem
            valid_fields[tname] = set()
            for line in tfile.read_text(encoding="utf-8").splitlines():
                if line.startswith("\tcolumn "):
                    valid_fields[tname].add(line.split("\tcolumn ", 1)[1].strip().strip("'"))
                elif line.startswith("\tmeasure "):
                    valid_fields[tname].add(line.split("\tmeasure ", 1)[1].split("=", 1)[0].strip().strip("'"))

        for vpath in (PBI_DIR / "Olist_BI.Report").rglob("visual.json"):
            vis = json.loads(vpath.read_text(encoding="utf-8"))
            title_props = (
                vis["visual"]
                .get("visualContainerObjects", {})
                .get("title", [{}])[0]
                .get("properties", {})
            )
            title_val = title_props.get("text", {}).get("expr", {}).get("Literal", {}).get("Value")
            if title_val is not None:
                self.assertTrue(title_val.startswith("'") and title_val.endswith("'"), f"{vpath}: {title_val}")
                self.assertNotIn("'", title_val[1:-1].replace("''", ""), f"{vpath}: unescaped quote in {title_val}")
            for bucket in vis["visual"]["query"]["queryState"].values():
                for proj in bucket["projections"]:
                    qref = proj["queryRef"]
                    entity, prop = qref.split(".", 1)
                    self.assertIn(entity, valid_fields, f"{vpath}: unknown entity {entity}")
                    self.assertIn(prop, valid_fields[entity], f"{vpath}: unknown field {qref}")

    def test_figures_report_and_slides_exist(self) -> None:
        for fname in [
            "schema_constellation.png",
            "fig01_monthly_revenue.png",
            "fig02_top_categories.png",
            "fig03_delay_vs_review.png",
            "fig04_states_logistics.png",
            "fig05_payments_reviews.png",
        ]:
            self.assertTrue((FIG_DIR / fname).stat().st_size > 10_000, fname)
        self.assertTrue((ROOT / "docs" / "rapport.pdf").stat().st_size > 100_000)
        self.assertTrue((ROOT / "presentation" / "index.html").stat().st_size > 5_000)


if __name__ == "__main__":
    unittest.main()
