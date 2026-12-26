# Specification: Olist E-Commerce Power BI Project

## 1. Purpose
School project matching `CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx` directly. No extra frameworks, forecasting models, MCP servers, SQLite warehouses, or web dashboards.

Team (L3 BI, 2026-2027): Aziz Tabakh, Wissal Jaaref, Ikbel Matmati.

## 2. Data Sources (`data/raw/`)
9 official Olist CSV files (1,550,922 rows total):
- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_products_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_order_payments_dataset.csv`
- `olist_order_reviews_dataset.csv`
- `olist_geolocation_dataset.csv` (documented in report; excluded from Power BI import for performance because city and state already exist in customers and sellers)
- `product_category_name_translation.csv` (merged into `Dim_Product` in Power Query)

## 3. Dimensional Model (Fact Constellation)
Power Query M reads directly from `#"Source Folder"` pointing to `data/raw/`.

Dimensions (5):
- `Dim_Date` (generated in M, `2016-09-01` to `2018-10-31`)
- `Dim_Customer` (1 row per `customer_id`, zip padded to 5 chars, macro-region)
- `Dim_Product` (1 row per `product_id`, typos fixed, English category merged, volume cm3)
- `Dim_Seller` (1 row per `seller_id`, zip padded to 5 chars, macro-region)
- `Dim_Payment_Type` (1 row per distinct `payment_type`, French label)

Facts (4):
- `Fact_Orders` (1 row per `order_id`, lifecycle dates, delivery days, delay days, late flag, delay bucket)
- `Fact_Order_Items` (1 row per `order_id` + `order_item_id`, `price`, `freight_value`, `item_total`)
- `Fact_Payments` (1 row per `order_id` + `payment_sequential`, `payment_type`, `payment_installments`, `payment_value`)
- `Fact_Reviews` (1 row per deduplicated `(review_id, order_id)`, `review_score`, `has_comment`)

Relationships (8 active, `1:*`, single-direction):
- `Fact_Orders.purchase_date -> Dim_Date.date_key`
- `Fact_Orders.customer_id -> Dim_Customer.customer_id`
- `Fact_Order_Items.order_id -> Fact_Orders.order_id`
- `Fact_Order_Items.product_id -> Dim_Product.product_id`
- `Fact_Order_Items.seller_id -> Dim_Seller.seller_id`
- `Fact_Payments.order_id -> Fact_Orders.order_id`
- `Fact_Payments.payment_type -> Dim_Payment_Type.payment_type`
- `Fact_Reviews.order_id -> Fact_Orders.order_id`

## 4. Core DAX Measures (18)
Ventes: `Total Revenue`, `Total Orders`, `Average Order Value`, `Gross Order Value`, `Cancellation Rate %`
Temporel: `Revenue PM`, `Revenue MoM %`, `Revenue YoY %`
Clients: `Unique Customers`, `Repeat Customer Rate %`, `Revenue per Customer`
Produits et Paiements: `Total Items Sold`, `Active Sellers`, `Total Payments Value`
Logistique et Avis: `Total Freight`, `Avg Delivery Days`, `Late Delivery Rate %`, `Avg Review Score`

## 5. Power BI Report Pages (4)
1. `Vue d'ensemble` (`pg01Executive`)
2. `Clients` (`pg02Customers`)
3. `Produits et Vendeurs` (`pg03ProductsSellers`)
4. `Logistique et Avis` (`pg04Logistics`)

## 6. Deliverables
1. `docs/rapport.pdf` (from `docs/rapport.tex`): 8 sections matching `CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx` + optional Bonus section 9 (Power BI Service).
2. `powerbi/Olist_BI.pbip` (ready to open in Power BI Desktop on Windows and save as `Olist_BI.pbix`).
3. `data/raw/*.csv` (9 official CSVs + source references).
4. `presentation/index.html` (10-slide French defense deck for 3 members).
5. Plain guides: `README.md`, `GUIDE_WINDOWS_ET_BILAN.txt`, `EXPLICATION_EQUIPE.txt`.
