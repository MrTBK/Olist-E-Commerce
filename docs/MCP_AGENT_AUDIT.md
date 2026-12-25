# MCP Agent Audit — `ai_agent/mcp_server.py`

**Database access:** Read-only SQLite URI (`file:...?mode=ro`).  
**Validation:** Pydantic v2 (`Literal` whitelists, numeric bounds `ge`/`le`), parameterized `?` SQL bindings.  
**Transport caveat:** `mcp` SDK (`FastMCP.run()`) is **not installed** in this Linux Python 3.14 environment, so tool execution is verified at the Python/Pydantic/SQLite layer only (`ai_agent/test_mcp_server.py`).

---

## 1. Defects Found & Fixed

| Function | Original Defect | Impact | Fix Applied |
|---|---|---|---|
| `get_logistics_performance` | `LEFT JOIN Fact_Reviews r ON o.order_id = r.order_id` without pre-aggregation | **Fan-out bug:** 547 multi-review orders inflated late orders `6,534 -> 6,562` (+28) and denominator `96,470 -> 96,999` (+529) | Pre-aggregated `Fact_Reviews` per `order_id` inside `order_reviews` CTE before joining to `Fact_Orders` |
| `get_monthly_trend` | Inner `JOIN` to items and `COUNT(DISTINCT o.order_id)` denominator for late rate | Inconsistent with `get_kpi_summary` and DAX `[Late Delivery Rate %]` on the 8 undated delivered orders | Switched to `LEFT JOIN` and `NULLIF(SUM(o.is_delivered), 0)` denominator |
| `DIMENSION_SQL` | Dead `"payment_type"` key not allowed in `RevenueByDimensionInput` | Maintenance hazard (would fan out if enabled against `Fact_Order_Items`) | Removed dead key |
| `get_kpi_summary` / `get_monthly_trend` | Unbounded `year: int \| None` | Allowed arbitrary out-of-range integers | Added `YearFilterInput(ge=2016, le=2018)` |
| `ForecastLookupInput` | Referenced deleted `Ensemble_Top3_InvMAPE` and `mape_backtest` | Broken after Phase 6 leakage-free benchmark | Synced all 11 valid model names + `wape_val`, `wape_test`, `mape_test`, `is_selected` |
| Missing tools | No tools for repeat customers, seller delivery performance, or data quality summary | Couldn't answer 3 core BI questions directly | Added `get_repeat_customer_metrics`, `get_seller_performance`, `get_data_quality_summary` |

---

## 2. Verification Against 7 Realistic BI Questions (`ai_agent/test_mcp_server.py`)

| # | Question | Tool Called | Verified Answer | SQL Parity |
|---|---|---|---|---|
| Q1 | Total delivered product revenue? | `get_kpi_summary()` | `13,221,498.11 BRL` (`96,478` delivered orders, `96,470` dated, `6.77%` late rate) | Exact |
| Q2 | Top revenue category? | `get_revenue_by_dimension(category, top_n=5)` | `health_beauty` (`1,233,131.72 BRL`, `8,647` orders) | Exact |
| Q3 | Region with highest late delivery rate? | `get_logistics_performance(macro_region)` | `Nordeste` (`12.72%`, `20.01 d`, `9,044` orders; sum across regions = `96,470` = zero fan-out) | Exact |
| Q4 | Repeat customer rate? | `get_repeat_customer_metrics()` | `2,801 / 93,358 = 3.00%` (`customer_unique_id`) | Exact |
| Q5 | Compare 2017 vs 2018 revenue? | `get_monthly_trend(2017)` vs `(2018)` Jan–Aug | `2,993,456.13` vs `7,218,125.12 BRL` (`+141.13%`) | Exact |
| Q6 | Weakest sellers on delivery? | `get_seller_performance(min_orders=50, late_rate_desc)` | `54965bbe` (`Foz Do Iguacu, PR`, `30.14%` late, `73` orders, `3.14/5`) | Exact |
| Q7 | Next 3 months forecast? | `get_forecast_metrics(Ensemble_Top3_Val)` | `2018-09`: `910,388.92`, `2018-10`: `937,081.11`, `2018-11`: `954,138.75 BRL` *(caveat: 14.86% Hold-Out Test WAPE)* | Exact |

**Security & boundary tests passed:**
- SQL injection strings rejected by Pydantic `Literal` validation (`"price; DROP TABLE Fact_Orders;--"`).
- Disallowed dimensions (`"payment_type"`, `"unknown"`) rejected.
- Out-of-range years (`2015`, `2025`) rejected.
- Live read-only SQLite URI (`?mode=ro`) blocks writes at the database layer.
