# Dimensional Model Review — Olist Fact Constellation

**Model:** `powerbi/Olist_BI.SemanticModel/definition/relationships.tmdl` & `data/warehouse/olist_dw.sqlite`  
**Architecture:** Fact Constellation (Galaxy Schema) with 6 shared dimensions + 5 fact tables. No redesign needed; grain and single-direction paths are sound, with documented cross-filtering limits.

---

## 1. Table Grains & Keys

| Table | Role | Grain (1 row =) | Primary Key | Rows |
|---|---|---|---|---:|
| `Dim_Date` | Shared Dim | 1 calendar day (`2016-09-01`..`2019-03-31`) | `date_key` | 942 |
| `Dim_Geography` | Snowflake Dim | 1 Brazilian 5-digit ZIP prefix centroid | `zip_code_prefix` | 19,010 |
| `Dim_Customer` | Dim | 1 order-scoped customer record (`customer_id`) | `customer_id` | 99,441 |
| `Dim_Product` | Dim | 1 product SKU | `product_id` | 32,951 |
| `Dim_Seller` | Dim | 1 seller account | `seller_id` | 3,095 |
| `Dim_Payment_Type` | Dim | 1 payment method | `payment_type` | 5 |
| `Fact_Orders` | Fact / Bridge | 1 customer order | `order_id` | 99,441 |
| `Fact_Order_Items` | Fact | 1 line item within an order | `(order_id, order_item_id)` | 112,650 |
| `Fact_Payments` | Fact | 1 payment transaction sequence on an order | `(order_id, payment_sequential)` | 103,886 |
| `Fact_Reviews` | Fact | 1 review attached to an order | `(review_id, order_id)` | 99,224 |
| `Fact_Forecast` | Aggregate Fact | 1 month × 1 model series | `(month_date, model_name)` | 50* |

*Row count in `Fact_Forecast` updates after Phase 6 leakage-free benchmark (8 models + Actual + selected model/ensemble).

---

## 2. Relationships & Cardinalities (`relationships.tmdl`)

All **10 active relationships** are **Many-to-One (`*:1`)** with **single-direction** cross-filtering (`Single`):

1. `Fact_Orders.purchase_date -> Dim_Date.date_key`
2. `Fact_Orders.customer_id -> Dim_Customer.customer_id`
3. `Dim_Customer.zip_code_prefix -> Dim_Geography.zip_code_prefix` *(280 customer ZIPs missing in geolocation -> blank lat/lng only; customer row preserved via Left Join behavior in Power BI)*
4. `Fact_Order_Items.order_id -> Fact_Orders.order_id`
5. `Fact_Order_Items.product_id -> Dim_Product.product_id`
6. `Fact_Order_Items.seller_id -> Dim_Seller.seller_id`
7. `Fact_Payments.order_id -> Fact_Orders.order_id`
8. `Fact_Payments.payment_type -> Dim_Payment_Type.payment_type`
9. `Fact_Reviews.order_id -> Fact_Orders.order_id`
10. `Fact_Forecast.month_date -> Dim_Date.date_key`

**Checks verified against SQLite (`0` PK duplicates, `0` orphan FKs across all 8 warehouse FK joins):**
- Zero many-to-many relationships.
- Zero inactive/ambiguous paths (`Dim_Seller` is intentionally NOT joined to `Dim_Geography` to avoid a diamond cycle with `Dim_Customer`).
- Zero circular dependencies.
- `Fact_Forecast` has `0` months outside `Dim_Date` (`2016-09-01`..`2019-03-31`).

---

## 3. Fan-Out & Double-Counting Analysis

**Why fact-to-fact joins are dangerous:**
- `Fact_Orders` (99,441) : `Fact_Order_Items` (112,650) -> **9,803 orders have >1 item**.
- `Fact_Orders` (99,441) : `Fact_Payments` (103,886) -> multi-method/voucher splits.
- `Fact_Orders` (99,441) : `Fact_Reviews` (99,224) -> **547 orders have >1 review**.

**Mitigations enforced:**
- In **Power BI / DAX**: measures aggregate strictly at each fact's native grain (`Fact_Order_Items` for revenue/freight, `Fact_Orders` with `DISTINCTCOUNT` for orders, `Fact_Payments` for payment amounts, `Fact_Reviews` for review scores). No calculated column pulls items/payments/reviews into `Fact_Orders` without aggregation.
- In **SQL / FastMCP**: pre-aggregate `Fact_Order_Items` or `Fact_Reviews` to `order_id` grain inside a CTE/subquery *before* joining to `Fact_Orders`. Both fan-out defects discovered in `sql/validation_queries.sql` (Query 1: `+13,719` orders) and `ai_agent/mcp_server.py` (`get_logistics_performance`: `+28` late orders) are now fixed.

---

## 4. Documented Filter Propagation Caveats

1. **`Dim_Product` / `Dim_Seller` filtering `Fact_Orders` / `Fact_Reviews`:** Because `Fact_Order_Items -> Fact_Orders` is single-direction, selecting a product category or seller **filters** item revenue/freight/items sold, but does **NOT** filter `[Total Orders]`, `[Late Delivery Rate %]`, or `[Avg Review Score]`. For seller/product-scoped order counts in visuals, use `DISTINCTCOUNT('Fact_Order_Items'[order_id])` (or add a dedicated measure with `CROSSFILTER` only inside `CALCULATE`).
2. **`Dim_Customer` granularity:** `Dim_Customer` is keyed by `customer_id` (one row per order) while RFM columns reflect `customer_unique_id`. Repeating a customer's RFM metrics across rows must always be deduplicated by `customer_unique_id` (already handled in `data_quality_report.json` and `[Unique Customers]`/`[Repeat Customers]` measures via `CROSSFILTER`).
3. **`Dim_Geography` coverage:** 280 customer records and 8 seller records reference 5-digit ZIP prefixes absent from `olist_geolocation_dataset.csv`. Geographic state/region analysis remains 100% complete because `customer_state` / `seller_state` and `macro_region` live directly on `Dim_Customer` / `Dim_Seller`.
