# ETL and Power Query Quality Review

**Python ETL:** `src/etl_pipeline.py`  
**Power Query Reference Scripts:** `powerbi/power_query/Fact_Orders.pq`, `powerbi/power_query/Raw_Products_Cleaning_Demo.pq`  
**Embedded TMDL Partitions:** 11 tables in `powerbi/Olist_BI.SemanticModel/definition/tables/*.tmdl`

---

## 1. Python ETL vs Power Query Responsibility Split

To prevent duplicated/conflicting transformations:
- **Python ETL (`src/etl_pipeline.py`)** performs heavy cleaning, upstream deduplication, geolocation bounding-box filtering and centroid aggregation, category translation (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`), Brazilian macro-region mapping, RFM quintile scoring, and outputs clean UTF-8 CSVs + SQLite warehouse + `data_quality_report.json`.
- **Power Query (M)** inside the `.tmdl` partitions performs **lightweight typed ingestion only** (`Csv.Document`, `PromoteHeaders`, explicit `TransformColumnTypes` with `"en-US"` locale so decimal dots never break on French Windows systems, and `Table.Distinct` safety guard). `Raw_Products_Cleaning_Demo.pq` is retained solely as academic proof of equivalent Power Query M cleaning steps.

*Benefit:* zero conflicting business rules between Python/SQLite and Power BI; fast Desktop refresh.

---

## 2. Transformation & Anomaly Audit Findings

| Area | Source Rows / Count | ETL Action | Status |
|---|---:|---|---|
| Geolocation exact duplicates | 261,831 | Removed exact 5-column duplicates | Verified |
| Geolocation out-of-Brazil coordinates | 33 | Dropped rows outside lat `[-34, 5.5]`, lng `[-74.5, -34]` | Verified |
| Geolocation centroid aggregation | 19,010 ZIPs | Mean lat/lng + modal city/state | Verified |
| Products missing category | 610 | Filled with explicit sentinel `"unknown"` | Verified |
| Products missing dimensions | 2 (6 zero weight/vol) | Filled `0.0` and documented | Verified |
| Missing `approved_at` | 160 | Preserved as `NULL` | Verified |
| Missing `carrier_date` | 1,783 | Preserved as `NULL` | Verified |
| Missing `delivered_date` | 2,965 (8 delivered) | Preserved as `NULL`; `is_delivered = 0` for duration calcs | Verified |
| Negative `delivery_days` | 0 | Nulled if `< 0` | Verified |
| **Negative `carrier_handoff_days`** | **1,334 (1,325 delivered)** | **Defect found & fixed:** previously kept values down to `-171.22` days (upstream timestamp inversion `carrier_date < approved_at`). Now nulled and logged (`orders_negative_carrier_handoff_nulled`), shifting `Avg Carrier Handoff Days` from `2.80` to `2.85` days | **Fixed** |
| Non-positive price / neg freight | 0 | Checked and logged | Verified |
| Zero/negative payment rows | 9 | Preserved (voucher/free orders) and logged | Verified |
| Review `(review_id, order_id)` dupes | 0 | Kept latest answer timestamp | Verified |
| Shared `review_id` across orders | 789 distinct IDs | Kept all rows using composite PK `(review_id, order_id)` | Verified |
| Customer / Seller ZIP not in geo | 280 / 8 | Preserved rows; state/region attributes intact on dim tables | Verified |

---

## 3. Repeatability & Idempotency Check

- `src/etl_pipeline.py` deletes and recreates `olist_dw.sqlite` and overwrites each `data/warehouse/*.csv` deterministically from `data/raw/` (sorted keys for `Dim_Geography`, `Dim_Payment_Type`, and `uids` for RFM).
- Re-running the ETL produces **zero duplicate records** and identical row counts/totals (verified by automated test in `tests/test_olist_bi.py`).

---

## 4. Power Query M Script Notes

- `expressions.tmdl`: Parameter `'Source Folder'` defaults to `"C:\\olist_powerbi\\data\\warehouse"`. Windows teammates update it once via *Transform data -> Edit parameters*.
- Locale `"en-US"` in `Table.TransformColumnTypes` is critical on French-locale Windows PCs (`12.34` would otherwise fail or misparse as text).
- All `.tmdl` CSV partitions read UTF-8 (`Encoding=65001`) with `QuoteStyle=QuoteStyle.Csv`.
- Native Power Query refresh remains **untested in Linux** (requires Power BI Desktop on Windows).
