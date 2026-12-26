# Simplification Plan

1. Remove extra artifacts outside `CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx` (MCP server, forecasting, standalone web dashboard, SQLite warehouse, audit markdown files, duplicate DOCX report).
2. Rebuild `powerbi/` with `src/build_pbip.py`:
   - `#"Source Folder"` points to `C:\olist_powerbi\data\raw`.
   - Embed readable Power Query M cleaning steps inside every `.tmdl` table partition and mirror them in `powerbi/power_query/*.pq`.
   - 5 dimensions + 4 facts, 8 single-direction `1:*` relationships, 18 DAX measures in `_Measures` and `powerbi/dax/olist_measures.dax`.
   - 4 PBIR report pages with clear titles, slicers, and simple navy/teal/coral theme.
3. Rewrite `src/generate_charts.py` to compute directly from `data/raw/` and produce `schema_constellation.png` + 5 clean figures (`fig01` to `fig05`).
4. Rewrite `src/build_latex_report.py` -> `docs/rapport.tex`, compile `docs/rapport.pdf` with `tectonic`. Follow the exact 8 sections + Bonus section of the doc.
5. Rewrite `src/build_presentation.py` -> `presentation/index.html` (10 plain French slides for Aziz, Wissal, Ikbel).
6. Update `README.md`, `GUIDE_WINDOWS_ET_BILAN.txt`, `EXPLICATION_EQUIPE.txt`.
7. Rewrite `tests/test_olist_bi.py` and run full verification (`unittest`, PBIP/TMDL/PBIR JSON checks, `tectonic` exit 0, figure checks).
