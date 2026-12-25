# Final Test Report — Olist E-Commerce BI

**Branch:** `audit/final-quality` (branched from `main` commit `da311aa`)  
**Environment:** Linux, Python 3.14.10, `numpy 2.5.5`, `pydantic 2.14.4`, `matplotlib 3.11.2`, `python-docx 1.2.0`, `sqlite3`, `tectonic`, `libreoffice`, `node`, Playwright Chromium.

---

## 1. Automated Verification Matrix

| Test / Check | Command Executed | Actual Result | Status | Evidence |
|---|---|---|---|---|
| ETL rebuild & carrier fix | `python3 src/etl_pipeline.py` | 10 CSVs + SQLite rebuilt; `orders_negative_carrier_handoff_nulled = 1334` | **PASS** | `data/warehouse/data_quality_report.json` |
| Leakage-free forecasting | `python3 src/forecasting.py` | `Fact_Forecast.csv` (80 rows); Val winner `Ensemble_Top3_Val` (`5.14%` Val / `14.86%` Test WAPE); `Naive` `4.71%` / `SES` `5.22%` / `Theta` `9.13%` Test WAPE | **PASS** | `data/warehouse/forecast_metrics.json` |
| DW integrity & reconciliation | `python3 src/validate_dw.py` | 11/11 PK unique, 8/8 FK 0 orphans, `0.00 BRL` CSV vs SQLite delta | **PASS** | `data/warehouse/kpi_summary.json` |
| Fixed SQL validation queries | `sqlite3 olist_dw.sqlite < sql/validation_queries.sql` | Q1: `99441 / 96478 / 96470 / 13221498.11` (no fan-out); all 7 queries ran cleanly | **PASS** | stdout verified |
| FastMCP tool layer (8 tools, 7 Qs) | `python3 ai_agent/test_mcp_server.py` | All 7 BI questions exact match, zero fan-out (`96,470`), SQL injection & bad years rejected, `1,550,922` raw rows | **PASS** | stdout verified |
| Unified `unittest` suite (9 tests) | `python3 -m unittest discover -s tests -v` | `Ran 9 tests in 7.086s — OK` | **PASS** | `tests/test_olist_bi.py` |
| PBIP structural validation | `validate_pbip.py powerbi/Olist_BI.pbip --no-pbir-cli` | `Result: 0 error(s), 0 warning(s)` | **PASS** | stdout verified |
| DAX static lint (47 measures) | `lint_dax.py powerbi/dax/olist_measures.dax` | `ok: 1 queries, no findings` | **PASS** | stdout verified |
| Charts & dashboard JSON build | `MPLCONFIGDIR=/tmp/mpl python3 src/generate_charts.py` | 9 PNG figures + `olist_dashboard_data.json` regenerated (fixed `top_sellers` fan-out) | **PASS** | `assets/figures/*.png` |
| Dashboard HTML build & JS syntax | `python3 src/build_dashboard.py` + `node --check` | `dashboard/index.html` (`85,733 B`), `JS OK`, 6 tabs | **PASS** | Visual Chromium screenshots |
| Dashboard visual review | Headless Chromium (`1440x960` Exec, `#fc`, `#dq` + `390x844` mobile) | Light IBCS theme clean; fixed x-axis overlap & table clipping on Forecast tab; fixed `.col-2` mobile stacking | **PASS** | Scratch PNGs inspected |
| LaTeX & Word PDF compile | `tectonic docs/rapport.tex` + LibreOffice `.docx -> .pdf` | `rapport.pdf` (10 pages, `1.65 MiB`), `Rapport_Projet_Power_BI_Olist.pdf` (`1.7 MB`), exit 0 | **PASS** | Pages 9-10 visually inspected |
| HTML presentation rebuild | `python3 src/build_presentation.py` | `presentation/index.html` (`38,680 B`) synced with 47 DAX, 1,550,922 rows, leakage-free forecast, 8 MCP tools | **PASS** | stdout verified |

---

## 2. Untested / Requires External Environment (Honest Status)

| Item | Reason Not Verified Here | Manual Procedure |
|---|---|---|
| Native Power BI Desktop `.pbip` open & refresh | Microsoft Power BI Desktop is Windows-only | Follow `GUIDE_WINDOWS_ET_BILAN.txt` steps 1–10 on Windows |
| Live Power Query M refresh & `"en-US"` locale parse | Requires Desktop Mashup Engine | Refresh after setting `Source Folder` parameter on Windows |
| Live VertiPaq DAX evaluation (`SAMEPERIODLASTYEAR`, `CROSSFILTER`) | Requires Analysis Services / Desktop | Compare rendered KPI cards against `data/warehouse/kpi_summary.json` |
| Binary `.pbix` deliverable & GUI screenshots | Requires Power BI Desktop | *File -> Save As -> `Olist_BI.pbix`* on Windows + capture PQ / Model / Report pages |
| Live FastMCP stdio/SSE server (`FastMCP.run()`) | `mcp` SDK package not installed in Python 3.14 | `pip install mcp` then run `python3 ai_agent/mcp_server.py` |
| Interactive browser console errors for CDN GSAP/Lenis | Sandbox blocks external network requests | Open `dashboard/index.html` online in Chrome DevTools and verify Console has 0 errors |
