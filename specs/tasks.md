# Tasks Checklist

- [x] Install `lukasreese/powerbi-claude-skills` and `data-goblin/power-bi-agentic-development` into `~/.local/share/skill-sources/` and register 37 skills in `~/.gemini/antigravity/skill-groups/`
- [x] Finish downloading all 9 official Olist CSV datasets to `data/raw/`
- [x] Profile raw CSVs and run `src/etl_pipeline.py` to build `data/warehouse/*.csv`, `olist_dw.sqlite`, and `data_quality_report.json`
- [x] Implement and run `src/forecasting.py` (rolling-origin backtest + inverse-MAPE ensemble -> `Fact_Forecast`)
- [x] Write `sql/validation_queries.sql` and run `src/validate_dw.py` (PK/FK/KPI reconciliation)
- [x] Generate Power Query scripts (`powerbi/power_query/*.pq`), DAX catalog (`powerbi/dax/olist_measures.dax`), and full PBIP/TMDL/PBIR project (`powerbi/Olist_BI.pbip`)
- [x] Validate PBIP structure (`validate_pbip.py --no-pbir-cli`) and 41 visual bindings against TMDL
- [x] Implement and test `ai_agent/mcp_server.py` (typed SQLite tools matching FastMCP pattern)
- [x] Generate analytical charts and architecture diagrams (`assets/figures/*.png`) from real warehouse data
- [x] Build interactive portfolio dashboard (`dashboard/index.html`) with SVG charts, GSAP, Lenis, spotlight cards, and real data payload
- [x] Build French university digital report (`docs/Rapport_Projet_Power_BI_Olist.docx` + `.pdf`) following all 8 sections + bonus
- [x] Build French 3-member presentation deck (`presentation/index.html`)
- [x] Write `README.md` with Windows `.pbip` -> `.pbix` guide and Power BI Service checklist
- [x] Run end-to-end verification and visually inspect generated renders
