# Final Engineering Audit — Olist E-Commerce BI Project

**Repository:** `https://github.com/MrTBK/Olist-E-Commerce`  
**Audit baseline commit:** `da311aa` (`main`)  
**Audit branch:** `audit/final-quality`  
**Environment:** Linux, Python 3.14.10, `numpy 2.5.5`, `pydantic 2.14.4`, `matplotlib 3.11.2`, `python-docx 1.2.0`, `sqlite3`, `tectonic`, `pdftoppm`, `libreoffice`, `node`/`npm`.  
**Missing local tooling:** `pandas`, `scipy`, `statsmodels`, `pytest`, `mcp` SDK, and native **Microsoft Power BI Desktop** (Windows-only).

Status legend: **Implemented** | **Tested** | **Partially Tested** | **Untested (Windows/SDK required)**.

---

## 1. Component-by-Component Audit Summary

| Component | Path | Status | Defects / Gaps Found | Risk | Planned Fix | Verification Method |
|---|---|---|---|---|---|---|
| Raw data | `data/raw/*.csv` (9 CSVs, 1,550,922 rows) | Implemented | `olist_geolocation_dataset.csv` (59 MB) is gitignored; untouched read-only | Low | Keep untouched; verify checksums/row counts | Independent CSV script |
| Python ETL | `src/etl_pipeline.py` | Implemented / Partially Tested | No automated repeatability or row-count test suite; `reviews_shared_id_across_multiple_orders` counts IDs appearing >1 time rather than distinct IDs sharing orders (verify); `uid_monetary` sums item price only (must document); missing delivered dates need root-cause inspection | Medium | Document exact anomaly counts, verify repeatability (two consecutive runs match hashes), add `tests/` suite | `python3 -m unittest` |
| SQLite Warehouse | `data/warehouse/olist_dw.sqlite` | Implemented / Tested | Not tracked in Git (152 MB > 100 MB limit); rebuilt cleanly from ETL; no FK constraints declared in DDL (`FOREIGN KEY ... REFERENCES`) | Low-Medium | Document DDL PK/index design; verify all PK/FK integrity with SQL queries | `src/validate_dw.py` + `tests/` |
| SQL Validation | `sql/validation_queries.sql` | Implemented / **Defective** | **Query 1 bug**: `SUM(CASE WHEN o.is_delivered = 1 THEN 1 ELSE 0 END)` after `LEFT JOIN Fact_Order_Items` multiplies delivered orders by item count (~110k instead of 96,470). Query 5 joins `Fact_Reviews` directly to `Fact_Orders` (fan-out risk if order has multiple reviews) | **High** | Fix Query 1 with `COUNT(DISTINCT CASE WHEN o.is_delivered = 1 THEN o.order_id END)` and Query 5 with pre-aggregated reviews CTE; check all 7 queries | Execute SQL directly against `olist_dw.sqlite` |
| Power Query (M) | `powerbi/power_query/*.pq`, `*.tmdl` | Implemented / Untested in Desktop | `Fact_Orders.pq` omits explicit handling for blank strings vs nulls in `Csv.Document`; `expressions.tmdl` points to `C:\olist_powerbi\data\warehouse` (must be updated per PC); no Power Query duplicate-step waste check documented | Medium | Document Python-vs-M responsibility boundary; verify `ChangedTypes` & null handling across all `.tmdl` partitions | Static inspection + Windows Desktop checklist |
| Semantic Model / TMDL | `powerbi/Olist_BI.SemanticModel/` | Implemented / Partially Tested | 10 single-direction 1:* relationships; `Dim_Product`/`Dim_Seller` do not cross-filter `Fact_Orders`/`Fact_Reviews` (one-way `Fact_Order_Items -> Fact_Orders`); `Dim_Customer` zip lookup has 280 unmapped zips; `Fact_Orders` is both fact & bridge | Medium | Document exact grain, filter propagation caveats, and relationship rules; verify no circular/ambiguous paths | `tests/` + `docs/DIMENSIONAL_MODEL_REVIEW.md` |
| DAX Measures | `powerbi/dax/olist_measures.dax` & `_Measures.tmdl` | Implemented / Partially Tested | `SAMEPERIODLASTYEAR` on `Dim_Date` (ends `2019-03-31`) yields misleading YoY drop when filtering full year 2018 vs 2017; `Active Sellers`/`Active Products` include non-delivered statuses; `Avg Review Score`/`Review Count` include non-delivered statuses; `Total Payments Value` should not be labeled collected revenue | Medium | Audit all 45 measures individually; clarify/fix YoY comparison note & delivered-scope variants; keep working measures intact | Parity check vs SQLite + `docs/DAX_AUDIT.md` |
| PBIR Report | `powerbi/Olist_BI.Report/` | Implemented / Untested in Desktop | 5 pages, 41 visuals, light IBCS theme (`OlistTheme.json`). Cannot verify native Desktop rendering on Linux | Medium | Keep light theme; document exact Windows render verification & `.pbix` export steps | Static JSON audit + Windows manual check |
| Forecasting | `src/forecasting.py` | Implemented / **Defective** | **Data/selection leakage**: selects Top-3 models and weights using the exact same 4 months (`2018-05..2018-08`) reported as backtest score. Only 4 models tested (missing Naive, Moving Average, SES, Holt). Only MAPE computed (no MAE, RMSE, WAPE). Hardcoded `Theta` `alpha=0.5`. Forced Top-3 pulls in `AR1_Drift` (25.72% MAPE), degrading ensemble vs `Theta` (10.07%) | **High** | Redesign with strict chronological validation/test split (no leakage), 8 classical models, MAE/RMSE/MAPE/WAPE, zero-safe MAPE, trained parameters, honest winner selection, defensible intervals | Reproducible backtest + `tests/` + `docs/FORECASTING_METHODOLOGY.md` |
| FastMCP Agent | `ai_agent/mcp_server.py` | Implemented / **Defective** | **Fact-to-fact fan-out bug** in `get_logistics_performance` (`LEFT JOIN Fact_Reviews` multiplies `SUM(o.is_late)` on multi-review orders). `get_monthly_trend` uses inner `JOIN` and wrong late-rate denominator (`COUNT(DISTINCT order_id)` instead of `SUM(is_delivered)`). Dead `"payment_type"` key in `DIMENSION_SQL`. Missing year bounds on `get_kpi_summary`/`get_monthly_trend`. Missing tools for repeat customer rate, seller delivery performance, and data quality summary | **High** | Fix both SQL bugs, remove dead key, add Pydantic bounds + missing analytical tools, test 7 realistic BI questions against independent SQL | `ai_agent/test_mcp_server.py` + `tests/` |
| Web Dashboard | `src/build_dashboard.py`, `dashboard/index.html` | Implemented / Partially Tested | Light theme fixed in `da311aa`. **Missing dedicated Data Quality page**. Needs updated forecast metrics & honest model winner after Phase 6. Should also show Order Status Distribution, New vs Returning customers, and MCP realistic question examples. Only Exec tab visually screenshotted so far | Medium | Add dedicated **Qualite des Donnees** tab (real computed DQ metrics from `data_quality_report.json` + reconciliation diffs), update Forecast tab with leakage-free results, add Order Status visual, screenshot all key tabs + check console errors | Headless Chromium render + console check |
| Automated Tests | `ai_agent/test_mcp_server.py`, `src/validate_dw.py` | Partially Implemented | No unified `unittest` suite covering ETL repeatability, raw CSV reconciliation, forecasting leakage checks, dashboard JSON parity, and MCP edge cases | Medium | Add `tests/test_olist_bi.py` covering all verifiable invariants | `python3 -m unittest discover -s tests -v` |
| Academic Report | `docs/rapport.tex`, `docs/rapport.pdf` | Implemented / Needs Sync | Must sync with fixed forecasting methodology, SQL/MCP audit fixes, exact revenue terminology, DQ page findings, and an explicit university requirement traceability matrix | Medium | Update report generator (`src/build_latex_report.py`), regenerate charts if forecast changes, recompile PDF via `tectonic` | Compile exit 0 + inspect rendered pages |
| Presentation | `presentation/index.html` | Implemented / Needs Sync | 14-slide Swiss Modern deck; must reflect updated forecasting results, honest model selection, and Data Quality findings | Low-Medium | Update `src/build_presentation.py` and rebuild `presentation/index.html` | Verify HTML + zero em dashes + inspect slides |
| Binary `.pbix` | Missing (`powerbi/Olist_BI.pbip` ready) | **Not Deliverable on Linux** | Power BI Desktop does not run natively on Linux | High (academic requirement) | Document explicit Windows conversion/verification procedure in `GUIDE_WINDOWS_ET_BILAN.txt` and `README.md` | Manual execution on Windows Desktop |

---

## 2. Priority Fix Order

1. **Phase 2:** Independent raw-CSV vs SQLite KPI reconciliation and root-cause investigation of the 8 missing delivered dates, revenue terminology, repeat rate, and YoY growth.
2. **Phase 6:** Leakage-free forecasting benchmark (8 classical models, MAE/RMSE/MAPE/WAPE, proper val/test split, defensible prediction intervals, honest winner selection).
3. **Phase 3 & 4:** Dimensional model review, Power Query/ETL audit, fix `sql/validation_queries.sql` fan-out bugs, verify ETL idempotency.
4. **Phase 5:** Complete line-by-line audit of all 45 DAX measures (fix any genuine issues; keep correct measures intact).
5. **Phase 9:** Fix FastMCP fan-out/denominator bugs, add bounds and missing read-only tools, verify 7 realistic questions against SQL.
6. **Phase 7 & 8:** Improve web dashboard (Order Status, New vs Returning, updated Forecast, **dedicated Data Quality page**).
7. **Phase 10:** Sync LaTeX academic report (with traceability matrix), charts, and HTML presentation.
8. **Phase 11 & 12:** Windows `.pbix` checklist, unified automated `tests/` suite, `docs/FINAL_TEST_REPORT.md`, and clean Git commit.

---

## 3. Environment Constraints (Honest Boundary)

- **Achievable here:** Full Python ETL audit & repeatability, independent raw-CSV reconciliation, SQLite query/schema verification, DAX static audit & SQL parity checks, forecasting redesign & backtest reproduction, FastMCP tool verification (Python/Pydantic/SQLite layer), web dashboard build & headless Chromium verification, LaTeX PDF compilation (`tectonic`), HTML slide rebuild.
- **Not achievable on Linux:** Native Power BI Desktop opening of `Olist_BI.pbip`, native Power Query M execution against local Windows paths, native DAX engine evaluation in Analysis Services, Desktop GUI screenshots, and binary `.pbix` export. `mcp` SDK server transport (`FastMCP.run()`) is also untested locally because the `mcp` package is not installed in Python 3.14.
