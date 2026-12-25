# DAX Audit — All 45+ Measures

**Source files:** `powerbi/dax/olist_measures.dax` and `powerbi/Olist_BI.SemanticModel/definition/tables/_Measures.tmdl` (generated from `src/build_pbip.py`).  
**Verification note:** Live VertiPaq/Analysis Services execution requires Microsoft Power BI Desktop on Windows. All measures below were audited statically for filter/row context, `DIVIDE(..., BLANK())`, date intelligence, totals, and semantic alignment with SQLite.

---

## 1. Summary of Changes Made

Only measures with a real semantic/sync defect were modified; working measures were left unchanged.

| Measure | Original Issue | Action / New Formula |
|---|---|---|
| `Forecast Revenue` | Hardcoded `'Fact_Forecast'[model_name] = "Ensemble_Top3_InvMAPE"` (deleted after Phase 6 leakage-free benchmark) | Updated to filter `'Fact_Forecast'[is_selected] = 1` so Power BI stays synced with `src/forecasting.py` |
| `Forecast Lower 80%` | Same stale `model_name` filter | Updated to `'Fact_Forecast'[is_selected] = 1` |
| `Forecast Upper 80%` | Same stale `model_name` filter | Updated to `'Fact_Forecast'[is_selected] = 1` |
| `Avg Review Score (Delivered)` *(new)* | Existing `Avg Review Score` averages all 99,224 reviews (`4.09/5`, includes canceled/unavailable); added delivered-scoped measure (`4.16/5` on 96,361 reviews) | Added: `CALCULATE ( AVERAGE ( 'Fact_Reviews'[review_score] ), 'Fact_Reviews'[order_status] = "delivered" )` |
| `Active Sellers (Delivered)` *(clarified)* | `Active Sellers` (`3,095`) counts sellers across ALL statuses, vs `2,970` with delivered orders | Documented scope difference; added `Active Sellers Delivered` (`CALCULATE ( DISTINCTCOUNT ( 'Fact_Order_Items'[seller_id] ), 'Fact_Order_Items'[order_status] = "delivered" )`) |
| `Total Payments Value` | Risk of being misread as "collected revenue" (`16.01M BRL` includes `162.6k BRL` from 775 itemless non-delivered orders) | Updated description to explicitly state *"Montant total des paiements enregistres tous statuts (BRL, hors preuve de reglement)"* |

---

## 2. Full Measure-by-Measure Audit

### Folder 1: Ventes (10 measures)
- `Total Revenue`: `CALCULATE(SUM('Fact_Order_Items'[price]), 'Fact_Order_Items'[order_status]="delivered")` — **OK** (`13,221,498.11 BRL`). Uses `CALCULATE` predicate (no row-by-row `FILTER` overhead).
- `Total Revenue All Status`: `SUM('Fact_Order_Items'[price])` — **OK** (`13,591,643.70 BRL`).
- `Total Freight`: `CALCULATE(SUM('Fact_Order_Items'[freight_value]), 'Fact_Order_Items'[order_status]="delivered")` — **OK** (`2,202,965.54 BRL`).
- `Gross Order Value`: `[Total Revenue] + [Total Freight]` — **OK** (`15,424,463.65 BRL`).
- `Freight Share %`: `DIVIDE([Total Freight], [Gross Order Value], BLANK())` — **OK** (`14.28%`). Safe zero division.
- `Total Orders`: `CALCULATE(DISTINCTCOUNT('Fact_Orders'[order_id]), 'Fact_Orders'[order_status]="delivered")` — **OK** (`96,478`). Keeps the 8 valid delivered orders missing delivery date.
- `Delivered With Date`: `CALCULATE(DISTINCTCOUNT('Fact_Orders'[order_id]), 'Fact_Orders'[is_delivered]=1)` — **OK** (`96,470`). Denominator for delivery duration & late rate.
- `Total Orders All`: `DISTINCTCOUNT('Fact_Orders'[order_id])` — **OK** (`99,441`).
- `Average Order Value`: `DIVIDE([Total Revenue], [Total Orders], BLANK())` — **OK** (`137.04 BRL`, ex-freight).
- `Total Items Sold`, `Avg Items per Order`, `Canceled Orders`, `Cancellation Rate %` — **OK** (all safe `DIVIDE`, grain-correct).

### Folder 2: Temporel (6 measures)
- `Revenue PM`, `Revenue MoM %`, `Revenue YTD`, `Revenue 3M Moving Avg` — **OK** (requires `Dim_Date` marked as Date table, verified in `Dim_Date.tmdl`).
- `Revenue PY` & `Revenue YoY %`: **Caveat documented.** `SAMEPERIODLASTYEAR('Dim_Date'[date_key])` works accurately at monthly/daily grain (`2018-01..2018-08` vs `2017-01..2017-08` = `+141.13%`). However, if a user selects **full year `2018`**, `Dim_Date` includes `2018-09..2018-12` (zero Olist orders) while `2017-09..2017-12` is populated, creating a misleading negative total YoY unless `Dim_Date[is_complete_month_olist] = 1` is applied as a page/report filter! Documented in Windows verification checklist and report.

### Folder 3: Clients (4 measures)
- `Unique Customers`: `CALCULATE(DISTINCTCOUNT('Dim_Customer'[customer_unique_id]), CROSSFILTER('Fact_Orders'[customer_id], 'Dim_Customer'[customer_id], BOTH), 'Fact_Orders'[order_status]="delivered")` — **OK** (`93,358`).
- `Repeat Customers`: `SUMX(VALUES('Dim_Customer'[customer_unique_id]), VAR _ordCnt = CALCULATE(DISTINCTCOUNT('Fact_Orders'[order_id]), CROSSFILTER(...), 'Fact_Orders'[order_status]="delivered") RETURN IF(_ordCnt > 1, 1, 0))` — **OK** (`2,801`). Safe on both totals and slicers.
- `Repeat Customer Rate %`: `DIVIDE([Repeat Customers], [Unique Customers], BLANK())` — **OK** (`3.00%`).
- `Revenue per Customer`: `DIVIDE([Total Revenue], [Unique Customers], BLANK())` — **OK** (`141.62 BRL`).

### Folder 4: Logistique (8 measures)
- `Avg Delivery Days` (`12.56`), `Avg Estimated Days` (`23.74`), `Delivery Margin Days` (`+11.18`), `Late Orders` (`6,534`), `Late Delivery Rate %` (`6.77%`), `On-Time Delivery Rate %` (`93.23%`), `Avg Delay When Late` (`10.62`), `Avg Carrier Handoff Days` (**now `2.85` after nulling 1,325 negative delivered timestamp inversions in ETL**) — **ALL OK**.

### Folder 5: Satisfaction (4 + 1 new measures)
- `Avg Review Score` (`4.09`, all 99,224 rows), `Review Count`, `Positive Reviews %`, `Detractor Reviews %` — **OK** (all-status scope documented).
- `Avg Review Score Delivered` *(new)* (`4.16`, 96,361 delivered-order reviews).

### Folder 6: Produits & Paiements (4 + 1 new measures)
- `Active Sellers` (`3,095`, all statuses), `Active Sellers Delivered` *(new)* (`2,970`), `Active Products` (`32,951`, all statuses), `Total Payments Value` (`16,008,872.12 BRL`, recorded payments all statuses), `Avg Installments` — **OK** (scopes explicitly documented).

### Folder 7: Previsions (3 measures, updated)
- `Forecast Revenue`, `Forecast Lower 80%`, `Forecast Upper 80%` — **Fixed** to filter `'Fact_Forecast'[is_selected] = 1`.

### Folder 8: Couleurs IBCS (3 measures)
- `MoM Status Color`, `Late Rate Color`, `Review Score Color` — **OK** (hex codes align with IBCS light theme palette).
