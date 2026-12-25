# Technical Plan: Olist E-Commerce BI Solution

## 1. Architecture
```
[Official GitHub Raw CSVs (9 files)]
          |
          v
[src/etl_pipeline.py]  (pure Python stdlib + numpy)
  - Profiling & anomaly counts (duplicates, nulls, outliers, bad dates, geo bounds)
  - Cleaning, type normalization, category EN/FR translation, macro-region mapping
  - RFM customer segmentation (computed from delivered orders)
  - Star/constellation schema generation -> data/warehouse/*.csv + olist_dw.sqlite
  - Data quality JSON report -> data/warehouse/data_quality_report.json
          |
          v
[src/forecasting.py]  (numpy statistical ensemble, rolling-origin backtest)
  - Models: Seasonal Naive, Holt-Winters (damped additive), Theta, Seasonal AR(1)+Drift
  - Rolling-origin backtest across final 4 months of complete data
  - Inverse-MAPE weighted ensemble of top 3 models + residual prediction intervals
  - Outputs Fact_Forecast CSV + appends table to olist_dw.sqlite
          |
          +--> [src/validate_dw.py] (independent SQL vs Python KPI checks, exits non-zero on mismatch)
          +--> [powerbi/] (PBIP + TMDL semantic model + PBIR 4-page report + M scripts + DAX catalog)
          +--> [ai_agent/mcp_server.py] (Pydantic-typed SQLite tool layer matching FastMCP pattern)
          +--> [src/generate_charts.py] (publication-grade SVG/PNG diagrams + analytical charts)
          +--> [dashboard/index.html] (self-contained interactive web dashboard with ECharts + GSAP + Lenis)
          +--> [src/build_report.py] (python-docx + LibreOffice PDF conversion for 8-section FR report)
          +--> [src/build_presentation.py] (HTML slide deck + PDF export via LibreOffice / headless browser)
```

## 2. Technology Choices (YAGNI, Zero Unnecessary Installs)
- Python 3.14 (installed): `csv`, `sqlite3`, `json`, `numpy`, `matplotlib`, `PIL`, `python-docx`, `pydantic`, `Jinja2`.
- LibreOffice (`/usr/bin/libreoffice`): converts `.docx` -> `.pdf` and verifies layout visually with `read_file`.
- Node.js (`v26.15.0`) + browser check if Playwright/Chromium exists for dashboard/slide screenshots; fallback to inspecting HTML/SVGs and generating PNG previews cleanly.
- Power BI Project format: `definition.pbism` v4.2 (TMDL) + `definition.pbir` v2.0 (PBIR 4.0) + `compatibilityLevel: 1600` (maximum Windows Desktop compatibility without DAX UDFs).
- Design system for dashboard, charts, report, and slides:
  - Light/editorial executive analytics aesthetic for the Word report & charts (clean white/slate canvas, deep slate `#0F2942` primary, teal `#0E7C7B` secondary, coral/terracotta `#D95D39` alert/late, amber `#E09F3E` caution, sage `#2A9D8F` positive).
  - Dark layered glassmorphism command-center aesthetic for the interactive portfolio web dashboard (`#070D17` base, `#0E1A2B` surfaces, `1px rgba(255,255,255,0.08)` borders, radial mouse-following spotlight, `Plus Jakarta Sans` + `JetBrains Mono`, `tabular-nums`, asymmetrical Bento grid, GSAP + Lenis).

## 3. Team Work Split (3 Members — Documented in Report & Defense Deck)
- Membre 1 (Data Engineering & ETL): Sources, data profiling, Power Query / Python ETL, star/constellation schema, data quality report.
- Membre 2 (Semantic Model & DAX / Forecasting): TMDL model, relationships, `Dim_Date`, DAX KPIs & time intelligence, SQL validation, `Fact_Forecast` ensemble.
- Membre 3 (Visualization, AI Copilot & Storytelling): 4 dashboards (PBIR + web preview), UX/IBCS styling, FastMCP tool layer, business recommendations, report & presentation synthesis.

## 4. Verification Strategy
1. `python3 src/validate_dw.py`: asserts row counts, PK uniqueness, FK integrity, and SQL-vs-Python KPI parity (tolerance < 0.01).
2. `python3 <skill>/validate_pbip.py powerbi --no-pbir-cli`: asserts 0 errors.
3. Custom JSON validation over every `.json` file in `powerbi/` against Microsoft JSON schemas in `pbir-report-builder/references/json-schemas/`.
4. `python3 ai_agent/test_mcp_server.py`: tests every typed tool against real `olist_dw.sqlite`, including invalid input rejection.
5. LibreOffice PDF export + `read_file` visual inspection of rendered report pages and charts.
6. Verify dashboard JS syntax, JSON data integrity, and visual layout screenshots if headless browser is available.
