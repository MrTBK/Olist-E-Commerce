# Specification: Olist E-Commerce Business Intelligence Solution

## 1. Project Identity and Context
- Title: Conception et mise en oeuvre d'une solution decisionnelle E-Commerce (Olist) sous Microsoft Power BI
- Team: 3 members (Group project, dual target: university evaluation + GitHub/CV portfolio)
- Source brief: `CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx`
- Optional technical extension: `exempleucanfollowifitallowyou.txt` (classical forecasting table `Fact_Forecast` + typed FastMCP Python agent server over SQLite warehouse + zero-token chart rendering in interactive web dashboard)
- Build constraint: Built on Linux without Power BI Desktop. Binary `.pbix` export and Power BI Desktop GUI screenshots require opening the generated `powerbi/Olist_BI.pbip` project on Windows and saving as `.pbix`.

## 2. Domain and Business Questions
Domain: Brazilian E-Commerce marketplace (Olist, 2016-2018 public relational dataset).

Business questions answered by the dashboards:
1. How do revenue (GMV), orders, customers, and average order value (AOV) evolve over time (MoM, YoY, seasonality)?
2. Which product categories and sellers generate the most revenue, freight cost, and volume, and which underperform?
3. Who are the highest-value and repeat customers (RFM segmentation), how are they distributed by state, and how does satisfaction vary?
4. Where and when do delivery delays happen (actual vs estimated delivery, carrier delay, state/seller bottlenecks), and how do delays affect review scores?
5. What payment methods and installment counts dominate marketplace revenue?
6. What is the short-term revenue forecast for the next 6 months using classical inverse-MAPE ensembling?

## 3. Data Sources
Official Olist public dataset mirror: `https://github.com/olist/work-at-olist-data/tree/master/datasets` (same primary files distributed on Kaggle as `olistbr/brazilian-ecommerce`).
Files stored in `data/raw/`:
1. `olist_orders_dataset.csv`
2. `olist_order_items_dataset.csv`
3. `olist_customers_dataset.csv`
4. `olist_products_dataset.csv`
5. `olist_sellers_dataset.csv`
6. `olist_order_payments_dataset.csv`
7. `olist_order_reviews_dataset.csv`
8. `olist_geolocation_dataset.csv`
9. `product_category_name_translation.csv`

Exact row/column counts and data-quality metrics are computed programmatically during ETL and recorded in `data/warehouse/data_quality_report.json`.

## 4. Dimensional Model (Fact Constellation / Star Schema)
To avoid double-counting order revenue when joining multi-row items, payments, and reviews, each fact table enforces an explicit grain:

Fact tables:
- `Fact_Orders` (grain: 1 row per `order_id`): lifecycle timestamps, status, delivery durations (actual days, estimated days, delay days, late flag, approval hours, carrier handoff days).
- `Fact_Order_Items` (grain: 1 row per `order_id` + `order_item_id`): `price`, `freight_value`, `item_total`. Primary source for revenue/GMV.
- `Fact_Payments` (grain: 1 row per `order_id` + `payment_sequential`): `payment_type`, `payment_installments`, `payment_value`.
- `Fact_Reviews` (grain: 1 row per deduplicated `review_id` + `order_id`): `review_score`, has-comment flag, response latency days.
- `Fact_Forecast` (grain: 1 row per `month_date` + `model_name`): actual monthly revenue, 6-month forecast, 80%/95% residual intervals, backtest MAPE and ensemble weight.

Dimension tables:
- `Dim_Date` (grain: 1 row per calendar day spanning min to max order date + forecast horizon): year, quarter, month, month name (FR/EN), year-month sort key, day of week, weekend flag, fiscal/period helpers.
- `Dim_Customer` (grain: 1 row per `customer_id`): `customer_unique_id`, zip prefix, city, state, macro-region, RFM scores/segment (computed from delivered orders).
- `Dim_Product` (grain: 1 row per `product_id`): Portuguese & English category, grouped macro-category, weight, dimensions, volume, photo count.
- `Dim_Seller` (grain: 1 row per `seller_id`): zip prefix, city, state, macro-region.
- `Dim_Geography` (grain: 1 row per deduplicated `zip_code_prefix`): centroid latitude/longitude, city, state, macro-region (filtered to Brazilian bounding box).
- `Dim_Payment_Type` (grain: 1 row per distinct `payment_type`): code, label FR/EN.

## 5. Required KPIs (14 Core + Advanced)
| KPI | Formula / Grain | Target Visual |
|---|---|---|
| Chiffre d'affaires (GMV) | `SUM(Fact_Order_Items[price])` (delivered/valid orders option) | Card + Line |
| Valeur totale (GMV + Fret) | `SUM(Fact_Order_Items[item_total])` | Card |
| Nombre de commandes | `DISTINCTCOUNT(Fact_Orders[order_id])` | Card + Column |
| Nombre de clients uniques | `DISTINCTCOUNT(Dim_Customer[customer_unique_id])` | Card |
| Panier moyen (AOV) | `[Total Revenue] / [Delivered Orders]` | Card |
| Taux de clients recurrents | Returning `customer_unique_id` (>1 order) / total unique customers | Card + Donut |
| Delai moyen de livraison | `AVERAGE(Fact_Orders[delivery_days])` (delivered only) | Card + Bar |
| Taux de livraison en retard | Late delivered orders / total delivered orders | Card + Line + Map |
| Retard moyen (si retard) | Average `delay_days` where `delay_days > 0` | Card / Matrix |
| Score moyen d'avis | `AVERAGE(Fact_Reviews[review_score])` | Card + Bar |
| Cout total du fret | `SUM(Fact_Order_Items[freight_value])` | Card + Bar |
| Part du fret (%) | `[Total Freight] / [Gross Order Value]` | Line / Bar |
| Croissance mensuelle (MoM %) | `(CA M - CA M-1) / CA M-1` | Combo / Card |
| Comparaison annuelle (YoY %) | `(CA N - CA N-1) / CA N-1` (where full prior year exists) | KPI badge / Line |

Additional analytical features:
- RFM segmentation (Champions, Fideles, Potentiels, A risque, Perdus, Nouveaux)
- Pareto / revenue contribution by category and seller
- Correlation between delivery delay bucket and average review score
- 6-month revenue forecast via inverse-MAPE ensemble of Seasonal Naive, Holt-Winters, Theta, and SARIMA-style AR seasonal baseline

## 6. Acceptance Criteria & Deliverables
1. `data/raw/*.csv`: all 9 official Olist CSV files downloaded and documented with source URL.
2. `data/warehouse/*.csv` + `data/warehouse/olist_dw.sqlite`: cleaned star/constellation tables with automated data quality report and SQL-vs-Python reconciliation (0 discrepancies > 0.01 BRL).
3. `powerbi/Olist_BI.pbip` + `powerbi/Olist_BI.SemanticModel/` (TMDL) + `powerbi/Olist_BI.Report/` (PBIR): 4 report pages (Executive Overview, Customer Analytics, Product & Seller Performance, Logistics & Delivery) plus `powerbi/power_query/*.pq` and `powerbi/dax/olist_measures.dax` and `sql/validation_queries.sql`. Passes `validate_pbip.py --no-pbir-cli` with 0 errors.
4. `ai_agent/mcp_server.py`: typed FastMCP-compatible tool server (Pydantic schemas + parameterized SQLite queries) with unit/smoke tests passing.
5. `dashboard/index.html`: interactive portfolio web dashboard with real Olist metrics, 4 analytical views + Forecast + AI Tool-Query Explorer, ECharts visualizations, Lenis smooth scroll, GSAP hero/tab motion, spotlight cards, layered glassmorphism, and verified screenshots.
6. `docs/Rapport_Projet_Power_BI_Olist.docx` and `.pdf`: complete French university report following all 8 sections + bonus section of `CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx`, embedding real data tables, schema diagram, ETL flow, real high-DPI charts, and clear markers for Windows Power BI Desktop screenshots.
7. `presentation/Olist_BI_Presentation.pptx` (or HTML deck + PDF): French defense deck structured for a 3-member team presentation.
8. `README.md`: setup, reproducibility commands, Windows PBIP->`.pbix` conversion steps (10 min checklist), and Power BI Service bonus guide.
