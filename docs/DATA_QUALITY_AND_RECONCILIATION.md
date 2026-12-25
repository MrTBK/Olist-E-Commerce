# Data Quality and KPI Reconciliation Report

**Source:** Official Olist Brazilian E-Commerce CSVs (`data/raw/`, 9 files, 1,550,922 raw rows, untouched).  
**Warehouse:** `data/warehouse/olist_dw.sqlite` and 11 UTF-8 CSVs.  
**Precision:** Exact `decimal.Decimal` arithmetic for raw CSV verification; rounding tolerance `<= 0.01 BRL`.

---

## 1. Independent KPI Reconciliation (Raw CSV vs SQLite vs Dashboard vs DAX Spec)

| Metric (EN / FR) | Raw CSV (`Decimal`) | SQLite Warehouse | Dashboard JSON | DAX Formula Status | Diff |
|---|---|---|---|---|---|
| All orders / Commandes totales | 99,441 | 99,441 | 99,441 | `DISTINCTCOUNT('Fact_Orders'[order_id])` | 0 |
| Delivered orders (status) / Commandes livrees | 96,478 | 96,478 | 96,478 | `order_status = "delivered"` | 0 |
| Delivered with timestamp / Livrees avec date | 96,470 | 96,470 | 96,470 | `is_delivered = 1` | 0 |
| Delivered missing date / Livrees sans date | 8 | 8 | 8 | Derived (`96,478 - 96,470`) | 0 |
| Delivered product revenue / CA produits livre (BRL) | 13,221,498.11 | 13,221,498.11 | 13,221,498.11 | `CALCULATE(SUM('Fact_Order_Items'[price]), order_status="delivered")` | 0.00 |
| Delivered freight value / Fret livre (BRL) | 2,202,965.54 | 2,202,965.54 | 2,202,965.54 | `CALCULATE(SUM('Fact_Order_Items'[freight_value]), order_status="delivered")` | 0.00 |
| Delivered total order value / Valeur brute livree (BRL) | 15,424,463.65 | 15,424,463.65 | 15,424,463.65 | `[Total Revenue] + [Total Freight]` | 0.00 |
| Product revenue all statuses / CA produits tous statuts (BRL) | 13,591,643.70 | 13,591,643.70 | 13,591,643.70 | `SUM('Fact_Order_Items'[price])` | 0.00 |
| Freight all statuses / Fret tous statuts (BRL) | 2,256,599.44 | 2,256,599.44 | 2,256,599.44 | Not separately defined | 0.00 |
| Payment records all statuses / Paiements enregistres (BRL) | 16,008,872.12 | 16,008,872.12 | 16,008,872.12 | `SUM('Fact_Payments'[payment_value])` | 0.00 |
| Payment records delivered / Paiements commandes livrees (BRL) | 15,422,461.77 | 15,422,461.77 | N/A | Not yet separated | 0.00 |
| Average order value / Panier moyen (BRL, ex-freight) | 137.04 | 137.04 | 137.04 | `DIVIDE([Total Revenue], [Total Orders])` | 0.00 |
| Freight share / Part du fret (%) | 14.28% | 14.28% | 14.28% | `DIVIDE([Total Freight], [Gross Order Value])` | 0.00 |
| Unique customers (all) / Clients uniques (tous) | 96,096 | 96,096 | 96,096 | N/A | 0 |
| Unique customers (delivered) / Clients uniques (livres) | 93,358 | 93,358 | 93,358 | `DISTINCTCOUNT('Dim_Customer'[customer_unique_id])` + `CROSSFILTER` | 0 |
| Repeat customers (delivered) / Clients recurrents | 2,801 | 2,801 | 2,801 | `SUMX(VALUES(...), IF(_ordCnt > 1, 1, 0))` | 0 |
| Repeat customer rate (delivered) / Taux de recurrence | 3.0003% | 3.00% | 3.00% | `DIVIDE([Repeat Customers], [Unique Customers])` | 0.00 |
| Avg delivery time / Delai reel moyen (days) | 12.56 | 12.56 | 12.56 | `is_delivered = 1` (96,470 rows) | 0.00 |
| Late orders / Commandes en retard | 6,534 | 6,534 | 6,534 | `is_delivered = 1, is_late = 1` | 0 |
| Late delivery rate / Taux de retard (%) | 6.7731% | 6.77% | 6.77% | `DIVIDE([Late Orders], [Delivered With Date])` | 0.00 |
| Review score (all rows) / Note moyenne (tous avis) | 4.0864 | 4.09 | 4.09 | `AVERAGE('Fact_Reviews'[review_score])` (99,224 rows) | 0.00 |
| Review score (delivered only) / Note moyenne (livres) | 4.1557 | 4.16 | N/A | Not yet separated | 0.00 |
| YoY Jan-Aug 2018 vs 2017 (BRL / %) | 7,218,125.12 vs 2,993,456.13 (+141.13%) | +141.13% | +141.13% | See `DAX_AUDIT.md` full-year slicer caveat | 0.00 |

*Note on Power BI Desktop:* DAX formulas above are audited statically and verified against equivalent SQLite logic; live VertiPaq evaluation requires Power BI Desktop on Windows.

---

## 2. Investigation A — The 8 Delivered Orders Missing Delivery Dates

All 8 upstream orders with `order_status = 'delivered'` and `order_delivered_customer_date = NULL` were inspected directly in `data/raw/`:

| Order ID (prefix) | Purchase | Approved | Carrier | Estimated | Product (BRL) | Freight (BRL) | Payment (BRL) | Review |
|---|---|---|---|---|---:|---:|---:|---:|
| `2d1e2d5b` | 2017-11-28 | 2017-11-28 | 2017-11-30 | 2017-12-18 | 117.30 | 17.53 | 134.83 | 5 |
| `f5dd62b7` | 2018-06-20 | 2018-06-20 | 2018-06-25 | 2018-07-16 | 329.00 | 25.24 | 354.24 | 5 |
| `2ebdfc4f` | 2018-07-01 | 2018-07-01 | 2018-07-03 | 2018-07-30 | 139.00 | 19.07 | 158.07 | 5 |
| `e69f75a7` | 2018-07-01 | 2018-07-01 | 2018-07-03 | 2018-07-30 | 139.00 | 19.07 | 158.07 | 5 |
| `0d3268ba` | 2018-07-01 | 2018-07-01 | 2018-07-03 | 2018-07-24 | 188.99 | 15.63 | 204.62 | 5 |
| `2d858f45` | 2017-05-25 | 2017-05-25 | *(blank)* | 2017-06-23 | 179.00 | 15.00 | 194.00 | 5 |
| `ab7c89dc` | 2018-06-08 | 2018-06-08 | 2018-06-12 | 2018-06-26 | 110.99 | 9.13 | 120.12 | 1 |
| `20edc82c` | 2018-06-27 | 2018-06-27 | 2018-07-03 | 2018-07-19 | 45.90 | 9.07 | 54.97 | 5 |

**Totals:** `1,249.18 BRL` product price + `129.74 BRL` freight = `1,378.92 BRL` (exact payment match on all 8 orders).

**Conclusion:** These are legitimate upstream Olist delivered orders with incomplete carrier delivery timestamps (7 of 8 even received 5-star reviews). Not an ETL defect.  
**Rule:** Keep all 8 in `Total Orders` (`96,478`) and `Total Revenue` (`13,221,498.11 BRL`). Exclude them (`is_delivered = 1`, `96,470` rows) from duration and late-delivery denominators.

---

## 3. Investigation B — Revenue Terminology & Payment Delta

- **Product revenue (delivered) / Chiffre d'affaires produits livre:** `13,221,498.11 BRL` (`SUM(price)` where `order_status = 'delivered'`).
- **Freight revenue / Montant fret livre:** `2,202,965.54 BRL` (`SUM(freight_value)` where `order_status = 'delivered'`).
- **Total order value (delivered) / Valeur brute des commandes livrees (GOV):** `15,424,463.65 BRL` (`price + freight`).
- **Product revenue (all statuses):** `13,591,643.70 BRL` (includes shipped, processing, canceled, unavailable, invoiced).
- **Payment records (all statuses) / Montants de paiement enregistres:** `16,008,872.12 BRL` — **must NOT be called "collected revenue"**.
  - Why it exceeds all-status GOV (`15,848,243.14 BRL`) by `+160,628.98 BRL`: **775 orders without line items** (`603 unavailable`, `164 canceled`, `5 created`, `2 invoiced`, `1 shipped`) carry `162,591.95 BRL` in payment rows!
  - Why delivered payments (`15,422,461.77 BRL`) are **`-2,001.88 BRL` below delivered GOV** (`15,424,463.65 BRL`): 1 delivered order (`bfbd0f9bdef84302105ad712db648a6c`, `2016-09-15`, `134.97 + 8.49 = 143.46 BRL`) has **no payment record**, plus `320` delivered orders have `|payment - GOV| > 0.05 BRL` (net `-2,001.26 BRL`, reflecting rounding/vouchers/adjustments).

---

## 4. Investigation C — Repeat Customer Rate

- **Identifier:** `customer_unique_id` (96,096 distinct people), NOT `customer_id` (99,441 order-scoped keys; Olist assigns a new `customer_id` per order).
- **Formula (delivered):** `COUNT(DISTINCT customer_unique_id with >= 2 delivered orders) / COUNT(DISTINCT customer_unique_id with >= 1 delivered order)` = `2,801 / 93,358 = 3.0003%` (`3.00%`).
- **All-status reference:** `2,997 / 96,096 = 3.1188%` (`3.12%`).
- **Observation window:** `2016-09-04` to `2018-10-17` (most activity in `2017-01`..`2018-08`).

---

## 5. Investigation D — Equivalent-Period YoY Growth

- Comparing full-year 2018 against full-year 2017 is invalid because 2018 ends in August (only `16` orders in `2018-09` and `4` in `2018-10`).
- **Equivalent window (`Jan–Aug`):**
  - `2017-01` to `2017-08`: `2,993,456.13 BRL`
  - `2018-01` to `2018-08`: `7,218,125.12 BRL`
  - **Growth:** **`+141.13%`** (`+4,224,668.99 BRL`).
- Sparse edge months outside `2017-01..2018-08`: `2016-09` (4), `2016-10` (324), `2016-12` (1), `2018-09` (16), `2018-10` (4).

---

## 6. Investigation E — Fan-Out Defects Quantified (Fixed in Phases 4 & 9)

- **`sql/validation_queries.sql` Query 1:** `SUM(CASE WHEN o.is_delivered = 1 THEN 1 ELSE 0 END)` after `LEFT JOIN Fact_Order_Items` counted **110,189** delivered orders instead of **96,470** (**+13,719 inflation**, driven by **9,803 multi-item orders**).
- **`ai_agent/mcp_server.py` `get_logistics_performance`:** `LEFT JOIN Fact_Reviews` inflated late orders from **6,534** to **6,562** (+28) and denominator from **96,470** to **96,999** (+529), driven by **547 multi-review orders**.
- **Catalog & review scope distinction:**
  - `Fact_Reviews` all statuses: `99,224` reviews, avg `4.0864` (`4.09/5`). Delivered only: `96,361` reviews, avg `4.1557` (`4.16/5`).
  - Active sellers: `3,095` all statuses vs `2,970` delivered (`125` sellers with zero delivered orders).
  - Active products: `32,951` all statuses vs `32,216` delivered (`735` products with zero delivered orders).
- **Reviews shared ID:** `789` distinct `review_id` values appear across >1 order in raw data; warehouse PK is `(review_id, order_id)` so zero valid order-level review rows are dropped.
