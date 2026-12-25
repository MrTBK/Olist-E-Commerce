-- Olist E-Commerce Data Warehouse Validation Queries
-- Compare directly against Power BI DAX measures after refreshing Olist_BI.pbip

-- 1. Core KPI Summary (Delivered orders vs All orders)
-- Pre-aggregate Fact_Order_Items per order_id to prevent multi-item fan-out (9,803 orders have >1 item).
WITH order_items_agg AS (
    SELECT
        order_id,
        SUM(price) AS order_price,
        SUM(freight_value) AS order_freight,
        SUM(item_total) AS order_item_total
    FROM Fact_Order_Items
    GROUP BY order_id
)
SELECT
    COUNT(DISTINCT o.order_id) AS total_orders_all,
    SUM(CASE WHEN o.order_status = 'delivered' THEN 1 ELSE 0 END) AS total_orders_delivered_status,
    SUM(CASE WHEN o.is_delivered = 1 THEN 1 ELSE 0 END) AS total_orders_delivered_with_date,
    ROUND(SUM(i.order_price), 2) AS gmv_all_brl,
    ROUND(SUM(CASE WHEN o.order_status = 'delivered' THEN i.order_price ELSE 0 END), 2) AS gmv_delivered_brl,
    ROUND(SUM(i.order_freight), 2) AS freight_all_brl,
    ROUND(SUM(i.order_item_total), 2) AS gross_order_value_all_brl
FROM Fact_Orders o
LEFT JOIN order_items_agg i ON o.order_id = i.order_id;

-- 2. Unique Customers & Repeat Customer Rate (Delivered)
WITH cust_orders AS (
    SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS order_cnt
    FROM Fact_Orders o
    JOIN Dim_Customer c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT
    COUNT(*) AS unique_delivered_customers,
    SUM(CASE WHEN order_cnt > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN order_cnt > 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
FROM cust_orders;

-- 3. Logistics & Satisfaction Summary
SELECT
    ROUND(AVG(CASE WHEN is_delivered = 1 THEN delivery_days END), 2) AS avg_delivery_days,
    ROUND(AVG(CASE WHEN is_delivered = 1 THEN estimated_days END), 2) AS avg_estimated_days,
    ROUND(100.0 * SUM(CASE WHEN is_delivered = 1 THEN is_late ELSE 0 END) / SUM(is_delivered), 2) AS late_delivery_rate_pct,
    ROUND(AVG(CASE WHEN is_delivered = 1 AND delay_days > 0 THEN delay_days END), 2) AS avg_delay_days_when_late
FROM Fact_Orders;

-- 4. Average Review Score
SELECT
    COUNT(*) AS review_rows,
    ROUND(AVG(review_score), 3) AS avg_review_score
FROM Fact_Reviews;

-- 5. Delay Bucket vs Review Score (Core Insight)
-- Pre-aggregate Fact_Reviews per order_id to prevent multi-review fan-out (547 orders have >1 review).
WITH order_reviews AS (
    SELECT
        order_id,
        AVG(review_score) AS order_avg_review_score
    FROM Fact_Reviews
    GROUP BY order_id
)
SELECT
    o.delay_bucket,
    COUNT(*) AS orders,
    ROUND(AVG(r.order_avg_review_score), 2) AS avg_review_score
FROM Fact_Orders o
JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.is_delivered = 1
GROUP BY o.delay_bucket
ORDER BY avg_review_score DESC;

-- 6. Top 10 Categories by Delivered Revenue
SELECT
    p.category_en,
    p.macro_category_fr,
    ROUND(SUM(i.price), 2) AS revenue_brl,
    COUNT(DISTINCT i.order_id) AS orders,
    ROUND(100.0 * SUM(i.freight_value) / SUM(i.item_total), 2) AS freight_share_pct
FROM Fact_Order_Items i
JOIN Fact_Orders o ON i.order_id = o.order_id
JOIN Dim_Product p ON i.product_id = p.product_id
WHERE o.order_status = 'delivered'
GROUP BY p.category_en, p.macro_category_fr
ORDER BY revenue_brl DESC
LIMIT 10;

-- 7. Payment Method Breakdown
SELECT
    pt.payment_label_fr,
    COUNT(*) AS payment_transactions,
    ROUND(SUM(p.payment_value), 2) AS payment_total_brl,
    ROUND(AVG(p.payment_installments), 2) AS avg_installments
FROM Fact_Payments p
JOIN Dim_Payment_Type pt ON p.payment_type = pt.payment_type
GROUP BY pt.payment_label_fr
ORDER BY payment_total_brl DESC;
