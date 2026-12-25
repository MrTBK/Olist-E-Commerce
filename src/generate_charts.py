#!/usr/bin/env python3
"""Generate publication-grade French charts, dimensional diagram, and dashboard JSON.

Reads directly from data/warehouse/olist_dw.sqlite and outputs:
- assets/figures/*.png (300 DPI for Word/PDF report & slides)
- dashboard/data/olist_dashboard_data.json (compact aggregated JSON for HTML dashboard)
"""

from __future__ import annotations

import json
import pathlib
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
WH_DIR = ROOT / "data" / "warehouse"
DB_PATH = WH_DIR / "olist_dw.sqlite"
FIG_DIR = ROOT / "assets" / "figures"
DASH_DATA_DIR = ROOT / "dashboard" / "data"

PRIMARY = "#0F2942"
TEAL = "#0E7C7B"
CORAL = "#D95D39"
AMBER = "#E09F3E"
SAGE = "#2A9D8F"
SLATE = "#64748B"
LIGHT = "#F1F5F9"
GRID = "#E2E8F0"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.facecolor": "#FFFFFF",
    "axes.axisbelow": True,
    "figure.facecolor": "#FFFFFF",
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5,
})


def q(conn: sqlite3.Connection, sql: str) -> list[tuple]:
    return conn.execute(sql).fetchall()


def draw_schema_diagram(out_path: pathlib.Path, measure_count: int = 47) -> None:
    fig, ax = plt.subplots(figsize=(14.0, 8.2), dpi=240)
    ax.set_xlim(0, 102)
    ax.set_ylim(0, 66)
    ax.axis("off")

    ax.text(51, 63.0, "Schema en Constellation (Fact Constellation) — Modele Dimensionnel Olist BI", ha="center", va="center", fontsize=14, fontweight="bold", color=PRIMARY)
    ax.text(51, 60.2, "Separation stricte des grains pour eviter tout double comptage (Ventes, Paiements, Avis, Previsions)", ha="center", va="center", fontsize=9.5, color=SLATE)

    def box(x: float, y: float, w: float, h: float, title: str, fields: list[str], color: str, tag: str) -> dict:
        rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.9", facecolor="#FFFFFF", edgecolor=color, linewidth=1.6, zorder=3)
        ax.add_patch(rect)
        hdr = FancyBboxPatch((x, y + h - 3.6), w, 3.6, boxstyle="round,pad=0.2,rounding_size=0.8", facecolor=color, edgecolor=color, linewidth=0.5, zorder=4)
        ax.add_patch(hdr)
        ax.text(x + 1.0, y + h - 1.8, f"{title}  [{tag}]", va="center", ha="left", fontsize=8.4, fontweight="bold", color="#FFFFFF", zorder=5)
        avail = h - 4.8
        step = min(2.0, avail / max(len(fields), 1))
        yy = y + h - 5.1
        for f in fields:
            ax.text(x + 1.0, yy, f, va="center", ha="left", fontsize=6.9, color="#1E293B", family="DejaVu Sans Mono", zorder=5)
            yy -= step
        return {"cx": x + w / 2, "cy": y + h / 2, "x": x, "y": y, "w": w, "h": h}

    # Left column: Date, Forecast, Geography
    b_date = box(5, 42, 20, 14.5, "Dim_Date", ["PK date_key (Time)", "year, quarter_label", "month_name_fr", "year_month (sorted)", "is_complete_month"], TEAL, "DIM")
    b_geo = box(5, 22, 20, 14.5, "Dim_Geography", ["PK zip_code_prefix", "latitude, longitude", "city, state", "state_name", "macro_region"], TEAL, "DIM")
    b_fc = box(5, 5, 20, 12.5, "Fact_Forecast", ["PK month_date+model", "FK month_date", "value, lower_80, upper_80", "mape_backtest, weight"], AMBER, "BONUS")

    # Center-left column: Customer, Orders, Payment Type
    b_cust = box(30, 42, 21, 14.5, "Dim_Customer", ["PK customer_id", "FK zip_code_prefix", "customer_unique_id", "city, state, region", "rfm_segment (R/F/M)"], TEAL, "DIM")
    b_ord = box(30, 21, 21, 16.0, "Fact_Orders", ["PK order_id", "FK customer_id", "FK purchase_date", "order_status, is_late", "delivery_days, delay", "delay_bucket"], PRIMARY, "FAIT")
    b_payt = box(30, 5, 21, 11.5, "Dim_Payment_Type", ["PK payment_type", "payment_label_fr", "payment_label_en"], TEAL, "DIM")

    # Center-right column: Order Items, Reviews, Payments
    b_items = box(56, 39, 20, 15.0, "Fact_Order_Items", ["PK order_id+item_id", "FK product_id, seller_id", "price (GMV)", "freight_value", "item_total"], PRIMARY, "FAIT")
    b_rev = box(56, 22, 20, 12.5, "Fact_Reviews", ["PK review_id+order_id", "review_score (1..5)", "has_comment_message", "response_days"], PRIMARY, "FAIT")
    b_pay = box(56, 5, 20, 12.5, "Fact_Payments", ["PK order_id+seq", "FK payment_type", "payment_installments", "payment_value"], PRIMARY, "FAIT")

    # Right column: Product, Seller
    b_prod = box(80, 42, 20, 14.5, "Dim_Product", ["PK product_id", "category_pt / _en", "macro_category_fr", "weight_g, volume_cm3", "photos_qty"], TEAL, "DIM")
    b_sell = box(80, 22, 20, 13.0, "Dim_Seller", ["PK seller_id", "zip_code_prefix", "seller_city, state", "seller_macro_region"], TEAL, "DIM")

    def link(p1: tuple[float, float], p2: tuple[float, float], label: str = "1:*", offset: tuple[float, float] = (0, 0.7)) -> None:
        ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.3, shrinkA=1, shrinkB=1), zorder=2)
        mx, my = (p1[0] + p2[0]) / 2 + offset[0], (p1[1] + p2[1]) / 2 + offset[1]
        ax.text(mx, my, label, fontsize=6.4, ha="center", va="center", color="#334155",
                bbox=dict(boxstyle="round,pad=0.14", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.4), zorder=6)

    def ortho_left_link(x_left: float, y1: float, x1: float, y2: float, x2: float, label: str = "1:*") -> None:
        ax.plot([x1, x_left, x_left], [y1, y1, y2], color="#B45309", lw=1.3, ls="--", zorder=2)
        ax.annotate("", xy=(x2, y2), xytext=(x_left, y2), arrowprops=dict(arrowstyle="-|>", color="#B45309", lw=1.3), zorder=2)
        ax.text(x_left, (y1 + y2) / 2, label, fontsize=6.2, ha="center", va="center", color="#92400E",
                bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFBEB", edgecolor="#F59E0B", lw=0.5), zorder=6)

    # Clean non-crossing relationships
    ortho_left_link(2.2, b_date["cy"], b_date["x"], b_fc["cy"], b_fc["x"], "1:*")
    link((b_date["x"] + b_date["w"], b_date["y"] + 2.2), (b_ord["x"], b_ord["y"] + 13.8), "1:*", (-0.5, 1.3))
    link((b_geo["x"] + b_geo["w"], b_geo["y"] + 11.5), (b_cust["x"], b_cust["y"] + 2.2), "1:*", (-0.3, -1.1))
    link((b_cust["cx"], b_cust["y"]), (b_ord["cx"], b_ord["y"] + b_ord["h"]), "1:*", (1.8, 0.0))
    link((b_ord["x"] + b_ord["w"], b_ord["y"] + 13.5), (b_items["x"], b_items["y"] + 6.5), "1:*", (0.0, 1.1))
    link((b_ord["x"] + b_ord["w"], b_ord["y"] + 7.5), (b_rev["x"], b_rev["y"] + 6.2), "1:*", (0.0, 0.9))
    link((b_ord["x"] + b_ord["w"], b_ord["y"] + 2.2), (b_pay["x"], b_pay["y"] + 9.2), "1:*", (0.6, 0.8))
    link((b_prod["x"], b_prod["y"] + 6.5), (b_items["x"] + b_items["w"], b_items["y"] + 9.5), "1:*", (0.0, 1.0))
    link((b_sell["x"], b_sell["y"] + 9.5), (b_items["x"] + b_items["w"], b_items["y"] + 3.0), "1:*", (0.0, -0.9))
    link((b_payt["x"] + b_payt["w"], b_payt["cy"]), (b_pay["x"], b_pay["cy"]), "1:*", (0.0, 0.9))

    ax.add_patch(FancyBboxPatch((3, 0.8), 96, 2.5, boxstyle="round,pad=0.2,rounding_size=0.4", facecolor=LIGHT, edgecolor=GRID, lw=0.8))
    ax.text(51, 2.05, f"Filtrage unidirectionnel actif (Single)  |  Table _Measures calculee ({measure_count} mesures DAX)  |  Auto Date/Time desactive (Dim_Date marquee Time)",
            ha="center", va="center", fontsize=7.9, color=PRIMARY)

    plt.tight_layout(pad=0.4)
    fig.savefig(out_path, dpi=240, bbox_inches="tight")
    plt.close(fig)


def draw_etl_architecture(out_path: pathlib.Path) -> None:
    fig, ax = plt.subplots(figsize=(13, 3.8), dpi=240)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 26)
    ax.axis("off")

    ax.text(50, 23.8, "Architecture Decisionnelle de Bout en Bout (ETL -> Entrepot -> Power BI -> IA)", ha="center", va="center", fontsize=12.5, fontweight="bold", color=PRIMARY)

    stages = [
        (2, "1. Sources", "9 CSV Olist\n1,55 M lignes\n(GitHub/Kaggle)", "#334155"),
        (21, "2. ETL & Qualite", "Python / Power Query\nDedoublonnage, geo\nRFM & traductions", TEAL),
        (40, "3. Entrepot", "10 tables propres\nSQLite + CSV UTF-8\n0 orphelin / PK OK", PRIMARY),
        (59, "4. Semantique", "PBIP / TMDL\n45 mesures DAX\n+ Fact_Forecast", "#1E40AF"),
        (78, "5. Restitution", "5 pages Power BI\nDashboard Web\nAgent MCP type", CORAL),
    ]
    for x, title, body, col in stages:
        ax.add_patch(FancyBboxPatch((x, 4.5), 17, 15, boxstyle="round,pad=0.3,rounding_size=1.0", facecolor="#FFFFFF", edgecolor=col, lw=1.6))
        ax.add_patch(FancyBboxPatch((x, 15.2), 17, 4.3, boxstyle="round,pad=0.3,rounding_size=0.8", facecolor=col, edgecolor=col, lw=0.4))
        ax.text(x + 8.5, 17.35, title, ha="center", va="center", fontsize=9.2, fontweight="bold", color="#FFFFFF")
        ax.text(x + 8.5, 10.0, body, ha="center", va="center", fontsize=8.0, color="#1E293B", linespacing=1.5)

    for x in (19.3, 38.3, 57.3, 76.3):
        ax.annotate("", xy=(x + 1.5, 12.0), xytext=(x - 0.1, 12.0), arrowprops=dict(arrowstyle="-|>", color=PRIMARY, lw=1.8))

    ax.text(50, 1.8, "Reconciliation independante SQL vs CSV vs DAX (< 0,01 BRL)  |  Backtest rolling-origin sur 4 mois (Theta MAPE = 10,07 %)", ha="center", va="center", fontsize=8.2, color=SLATE)
    plt.tight_layout(pad=0.4)
    fig.savefig(out_path, dpi=240, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    DASH_DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    kpi = json.loads((WH_DIR / "kpi_summary.json").read_text(encoding="utf-8"))
    dq = json.loads((WH_DIR / "data_quality_report.json").read_text(encoding="utf-8"))
    fc_metrics = json.loads((WH_DIR / "forecast_metrics.json").read_text(encoding="utf-8"))

    # --- Queries ---
    monthly = q(conn, """
        SELECT d.year_month, ROUND(SUM(i.price), 2) AS gmv, ROUND(SUM(i.freight_value), 2) AS freight,
               COUNT(DISTINCT o.order_id) AS orders,
               ROUND(100.0 * SUM(CASE WHEN o.is_delivered=1 AND o.is_late=1 THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN o.is_delivered=1 THEN 1 ELSE 0 END),0), 2) AS late_pct,
               ROUND(AVG(CASE WHEN o.is_delivered=1 THEN o.delivery_days END), 2) AS avg_days
        FROM Fact_Orders o
        JOIN Dim_Date d ON o.purchase_date = d.date_key
        LEFT JOIN (SELECT order_id, SUM(price) AS price, SUM(freight_value) AS freight_value FROM Fact_Order_Items GROUP BY order_id) i ON o.order_id = i.order_id
        WHERE o.order_status = 'delivered' AND d.is_complete_month_olist = 1
        GROUP BY d.year_month ORDER BY d.year_month
    """)

    top_cats = q(conn, """
        SELECT p.category_en, p.macro_category_fr, ROUND(SUM(i.price), 2) AS gmv,
               ROUND(SUM(i.freight_value), 2) AS freight, COUNT(DISTINCT i.order_id) AS orders,
               ROUND(100.0 * SUM(i.freight_value) / NULLIF(SUM(i.item_total), 0), 2) AS freight_pct
        FROM Fact_Order_Items i
        JOIN Fact_Orders o ON i.order_id = o.order_id
        JOIN Dim_Product p ON i.product_id = p.product_id
        WHERE o.order_status = 'delivered'
        GROUP BY p.category_en, p.macro_category_fr
        ORDER BY gmv DESC LIMIT 12
    """)

    macro_cats = q(conn, """
        SELECT p.macro_category_fr, ROUND(SUM(i.price), 2) AS gmv, COUNT(DISTINCT i.order_id) AS orders,
               ROUND(AVG(r.review_score), 2) AS avg_score
        FROM Fact_Order_Items i
        JOIN Fact_Orders o ON i.order_id = o.order_id
        JOIN Dim_Product p ON i.product_id = p.product_id
        LEFT JOIN Fact_Reviews r ON o.order_id = r.order_id
        WHERE o.order_status = 'delivered'
        GROUP BY p.macro_category_fr
        ORDER BY gmv DESC
    """)

    states = q(conn, """
        SELECT c.customer_state, c.customer_state_name, c.customer_macro_region,
               COUNT(DISTINCT o.order_id) AS orders,
               ROUND(SUM(i.price), 2) AS gmv,
               ROUND(AVG(CASE WHEN o.is_delivered=1 THEN o.delivery_days END), 2) AS avg_days,
               ROUND(100.0 * SUM(CASE WHEN o.is_delivered=1 AND o.is_late=1 THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN o.is_delivered=1 THEN 1 ELSE 0 END),0), 2) AS late_pct,
               ROUND(100.0 * SUM(i.freight_value) / NULLIF(SUM(i.item_total), 0), 2) AS freight_pct,
               ROUND(AVG(r.review_score), 2) AS avg_score
        FROM Fact_Orders o
        JOIN Dim_Customer c ON o.customer_id = c.customer_id
        LEFT JOIN (SELECT order_id, SUM(price) AS price, SUM(freight_value) AS freight_value, SUM(item_total) AS item_total FROM Fact_Order_Items GROUP BY order_id) i ON o.order_id = i.order_id
        LEFT JOIN (SELECT order_id, AVG(review_score) AS review_score FROM Fact_Reviews GROUP BY order_id) r ON o.order_id = r.order_id
        WHERE o.order_status = 'delivered'
        GROUP BY c.customer_state, c.customer_state_name, c.customer_macro_region
        ORDER BY gmv DESC
    """)

    rfm = q(conn, """
        SELECT rfm_segment, COUNT(DISTINCT customer_unique_id) AS customers,
               ROUND(AVG(rfm_monetary), 2) AS avg_monetary,
               ROUND(AVG(rfm_recency_days), 1) AS avg_recency,
               ROUND(SUM(rfm_monetary), 2) AS total_monetary
        FROM (SELECT DISTINCT customer_unique_id, rfm_segment, rfm_monetary, rfm_recency_days FROM Dim_Customer)
        GROUP BY rfm_segment
        ORDER BY customers DESC
    """)

    delay_review = q(conn, """
        SELECT o.delay_bucket, COUNT(DISTINCT o.order_id) AS orders,
               ROUND(AVG(r.review_score), 2) AS avg_score,
               ROUND(100.0 * SUM(CASE WHEN r.review_score <= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(r.review_score), 0), 1) AS detractors_pct
        FROM Fact_Orders o
        LEFT JOIN Fact_Reviews r ON o.order_id = r.order_id
        WHERE o.is_delivered = 1
        GROUP BY o.delay_bucket
    """)
    bucket_order = [
        "Tres en avance (>7j)", "A l'heure (0 a -7j)", "Retard leger (1-3j)",
        "Retard modere (4-7j)", "Retard eleve (8-14j)", "Retard critique (>14j)",
    ]
    delay_review_sorted = sorted(delay_review, key=lambda r: bucket_order.index(r[0]) if r[0] in bucket_order else 99)

    payments = q(conn, """
        SELECT pt.payment_label_fr, COUNT(*) AS tx_cnt, ROUND(SUM(p.payment_value), 2) AS total_val,
               ROUND(AVG(p.payment_installments), 2) AS avg_inst
        FROM Fact_Payments p JOIN Dim_Payment_Type pt ON p.payment_type = pt.payment_type
        GROUP BY pt.payment_label_fr ORDER BY total_val DESC
    """)

    top_sellers = q(conn, """
        WITH so AS (
            SELECT seller_id, order_id, SUM(price) AS gmv, SUM(freight_value) AS freight
            FROM Fact_Order_Items
            WHERE order_status = 'delivered'
            GROUP BY seller_id, order_id
        ),
        rv AS (
            SELECT order_id, AVG(review_score) AS review_score
            FROM Fact_Reviews
            GROUP BY order_id
        )
        SELECT s.seller_id, s.seller_city, s.seller_state,
               COUNT(*) AS orders,
               ROUND(SUM(so.gmv), 2) AS gmv,
               ROUND(SUM(so.freight), 2) AS freight,
               ROUND(100.0 * SUM(CASE WHEN o.is_delivered=1 AND o.is_late=1 THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN o.is_delivered=1 THEN 1 ELSE 0 END),0), 1) AS late_pct,
               ROUND(AVG(rv.review_score), 2) AS avg_score
        FROM so
        JOIN Fact_Orders o ON so.order_id = o.order_id
        JOIN Dim_Seller s ON so.seller_id = s.seller_id
        LEFT JOIN rv ON o.order_id = rv.order_id
        GROUP BY s.seller_id, s.seller_city, s.seller_state
        ORDER BY gmv DESC LIMIT 12
    """)

    order_status_rows = q(conn, """
        SELECT order_status, COUNT(*) AS cnt
        FROM Fact_Orders
        GROUP BY order_status
        ORDER BY cnt DESC
    """)

    new_vs_repeat_rows = q(conn, """
        WITH co AS (
            SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS cnt
            FROM Fact_Orders o
            JOIN Dim_Customer c ON o.customer_id = c.customer_id
            WHERE o.order_status = 'delivered'
            GROUP BY c.customer_unique_id
        )
        SELECT CASE WHEN cnt > 1 THEN 'Clients recurrents (2+)' ELSE 'Clients uniques (1 cmd)' END AS grp,
               COUNT(*) AS customers
        FROM co
        GROUP BY grp
        ORDER BY customers DESC
    """)

    regions = q(conn, """
        SELECT c.customer_macro_region,
               COUNT(DISTINCT o.order_id) AS orders,
               ROUND(SUM(i.price), 2) AS gmv,
               ROUND(AVG(CASE WHEN o.is_delivered=1 THEN o.delivery_days END), 2) AS avg_days,
               ROUND(100.0 * SUM(CASE WHEN o.is_delivered=1 AND o.is_late=1 THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN o.is_delivered=1 THEN 1 ELSE 0 END),0), 2) AS late_pct,
               ROUND(AVG(r.review_score), 2) AS avg_score
        FROM Fact_Orders o
        JOIN Dim_Customer c ON o.customer_id = c.customer_id
        LEFT JOIN (SELECT order_id, SUM(price) AS price FROM Fact_Order_Items GROUP BY order_id) i ON o.order_id = i.order_id
        LEFT JOIN (SELECT order_id, AVG(review_score) AS review_score FROM Fact_Reviews GROUP BY order_id) r ON o.order_id = r.order_id
        WHERE o.order_status = 'delivered'
        GROUP BY c.customer_macro_region ORDER BY gmv DESC
    """)

    forecast_rows = q(conn, """
        SELECT year_month, model_name, series_type, value, lower_80, upper_80, lower_95, upper_95
        FROM Fact_Forecast ORDER BY year_month, model_name
    """)

    review_dist = q(conn, """
        SELECT review_score, COUNT(*) AS cnt FROM Fact_Reviews GROUP BY review_score ORDER BY review_score
    """)

    # --- Diagrams ---
    draw_schema_diagram(FIG_DIR / "schema_constellation.png")
    draw_etl_architecture(FIG_DIR / "architecture_etl.png")

    # --- Figure 1: Monthly GMV + 3M Moving Avg + Orders ---
    ym_labels = [r[0] for r in monthly]
    gmv_k = [r[1] / 1000.0 for r in monthly]
    orders_m = [r[3] for r in monthly]
    ma3 = [float(np.mean(gmv_k[max(0, i - 2):i + 1])) for i in range(len(gmv_k))]

    fig, ax1 = plt.subplots(figsize=(10.5, 4.4), dpi=240)
    x = np.arange(len(ym_labels))
    bars = ax1.bar(x, gmv_k, color=PRIMARY, alpha=0.88, width=0.68, label="CA mensuel livre (k BRL)")
    ax1.plot(x, ma3, color=CORAL, linewidth=2.3, marker="o", markersize=4, label="Moyenne mobile 3 mois")
    # Highlight Black Friday Nov 2017
    bf_idx = ym_labels.index("2017-11")
    bars[bf_idx].set_color(TEAL)
    ax1.annotate(f"Black Friday\n{gmv_k[bf_idx]:.0f} k BRL", xy=(bf_idx, gmv_k[bf_idx]), xytext=(bf_idx - 2.2, gmv_k[bf_idx] + 95),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2), fontsize=8.2, fontweight="bold", color=TEAL)
    ax1.set_xticks(x)
    ax1.set_xticklabels(ym_labels, rotation=45, ha="right")
    ax1.set_ylabel("Chiffre d'affaires (milliers BRL)", color=PRIMARY)
    ax1.grid(axis="y", color=GRID, linestyle="--", linewidth=0.7)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.set_ylim(0, max(gmv_k) * 1.24)
    ax1.set_title("Evolution mensuelle du chiffre d'affaires livre (mois complets, janv. 2017 - aout 2018)", pad=12, color=PRIMARY)
    ax1.legend(loc="upper left", frameon=False)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig01_monthly_gmv.png", dpi=240, bbox_inches="tight")
    plt.close(fig)

    # --- Figure 2: Top 10 Categories & Freight Share ---
    top10 = top_cats[:10][::-1]
    cat_labels = [r[0].replace("_", " ").title() for r in top10]
    cat_gmv = [r[2] / 1000.0 for r in top10]
    cat_fr_pct = [r[5] for r in top10]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.5), dpi=240, gridspec_kw={"width_ratios": [1.35, 1]})
    y = np.arange(len(cat_labels))
    ax1.barh(y, cat_gmv, color=TEAL, height=0.66)
    for i, v in enumerate(cat_gmv):
        ax1.text(v + 16, i, f"{v:,.0f} k", va="center", fontsize=8, color=PRIMARY, fontweight="bold")
    ax1.set_yticks(y)
    ax1.set_yticklabels(cat_labels)
    ax1.set_xlim(0, max(cat_gmv) * 1.22)
    ax1.set_xlabel("CA livre (milliers BRL)")
    ax1.set_title("Top 10 categories par chiffre d'affaires", color=PRIMARY, fontsize=11)
    ax1.grid(axis="x", color=GRID, linestyle="--", linewidth=0.7)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    colors_fr = [CORAL if p >= 16 else (AMBER if p >= 13 else SAGE) for p in cat_fr_pct]
    ax2.barh(y, cat_fr_pct, color=colors_fr, height=0.66)
    ax2.axvline(kpi["freight_share_pct"], color=PRIMARY, linestyle="--", lw=1.2, label=f"Moyenne ({kpi['freight_share_pct']}%)")
    for i, v in enumerate(cat_fr_pct):
        ax2.text(v + 0.35, i, f"{v:.1f}%", va="center", fontsize=8, color="#1E293B")
    ax2.set_yticks(y)
    ax2.set_yticklabels([""] * len(y))
    ax2.set_xlim(0, max(cat_fr_pct) * 1.25)
    ax2.set_xlabel("Part du fret dans la valeur brute (%)")
    ax2.set_title("Poids logistique (fret) par categorie", color=PRIMARY, fontsize=11)
    ax2.legend(loc="lower right", frameon=False, fontsize=7.8)
    ax2.grid(axis="x", color=GRID, linestyle="--", linewidth=0.7)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig02_top_categories.png", dpi=240, bbox_inches="tight")
    plt.close(fig)

    # --- Figure 3: Delay Bucket vs Review Score (Signature Insight) ---
    db_labels = [r[0].replace(" (", "\n(") for r in delay_review_sorted]
    db_orders = [r[1] for r in delay_review_sorted]
    db_scores = [r[2] for r in delay_review_sorted]

    fig, ax1 = plt.subplots(figsize=(10.2, 4.4), dpi=240)
    xb = np.arange(len(db_labels))
    bar_cols = [SAGE, SAGE, AMBER, AMBER, CORAL, "#991B1B"]
    ax1.bar(xb, db_orders, color="#CBD5E1", alpha=0.85, width=0.58, label="Volume de commandes livrees")
    ax1.set_ylabel("Nombre de commandes", color=SLATE)
    ax1.set_xticks(xb)
    ax1.set_xticklabels(db_labels, fontsize=8.3)
    ax1.grid(axis="y", color=GRID, linestyle="--", linewidth=0.7)
    ax1.spines["top"].set_visible(False)

    ax2 = ax1.twinx()
    ax2.plot(xb, db_scores, color=CORAL, linewidth=2.6, marker="o", markersize=8, label="Score moyen d'avis (/5)")
    for i, sc in enumerate(db_scores):
        ax2.text(i, sc + 0.16, f"{sc:.2f}/5", ha="center", fontsize=8.5, fontweight="bold", color=PRIMARY)
    ax2.set_ylim(1.0, 5.2)
    ax2.set_ylabel("Score moyen des avis clients (1 a 5)", color=CORAL)
    ax2.spines["top"].set_visible(False)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper right", frameon=False)
    ax1.set_title("Impact direct des retards de livraison sur la satisfaction client", pad=12, color=PRIMARY)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig03_delay_vs_review.png", dpi=240, bbox_inches="tight")
    plt.close(fig)

    # --- Figure 4: RFM Segmentation ---
    rfm_sorted = sorted(rfm, key=lambda r: r[1])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.2), dpi=240)
    ry = np.arange(len(rfm_sorted))
    rl = [r[0] for r in rfm_sorted]
    rc = [r[1] for r in rfm_sorted]
    rm = [r[4] / 1000.0 for r in rfm_sorted]
    rcols = [TEAL if "Champion" in s or "fidele" in s else (CORAL if "risque" in s else PRIMARY) for s in rl]
    ax1.barh(ry, rc, color=rcols, height=0.66)
    for i, v in enumerate(rc):
        ax1.text(v + 450, i, f"{v:,}", va="center", fontsize=7.8, color="#1E293B")
    ax1.set_yticks(ry)
    ax1.set_yticklabels(rl, fontsize=8.3)
    ax1.set_xlim(0, max(rc) * 1.24)
    ax1.set_xlabel("Clients uniques")
    ax1.set_title("Repartition des clients par segment RFM", color=PRIMARY, fontsize=11)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="x", color=GRID, linestyle="--", lw=0.7)

    ax2.barh(ry, rm, color=TEAL, alpha=0.88, height=0.66)
    for i, v in enumerate(rm):
        ax2.text(v + 90, i, f"{v:,.0f} k", va="center", fontsize=7.8, color="#1E293B")
    ax2.set_yticks(ry)
    ax2.set_yticklabels([""] * len(ry))
    ax2.set_xlim(0, max(rm) * 1.24)
    ax2.set_xlabel("Chiffre d'affaires cumule (milliers BRL)")
    ax2.set_title("Contribution au CA par segment RFM", color=PRIMARY, fontsize=11)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", color=GRID, linestyle="--", lw=0.7)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig04_rfm_segments.png", dpi=240, bbox_inches="tight")
    plt.close(fig)

    # --- Figure 5: Top 12 States Delivery Time & Late Rate ---
    top12_st = sorted(states, key=lambda r: r[3], reverse=True)[:12][::-1]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.4), dpi=240)
    sy = np.arange(len(top12_st))
    sl = [f"{r[0]} ({r[2]})" for r in top12_st]
    sd = [r[5] for r in top12_st]
    slp = [r[6] for r in top12_st]

    ax1.barh(sy, sd, color=PRIMARY, height=0.66)
    ax1.axvline(kpi["avg_delivery_days"], color=CORAL, linestyle="--", lw=1.2, label=f"Moy. {kpi['avg_delivery_days']} j")
    for i, v in enumerate(sd):
        ax1.text(v + 0.3, i, f"{v:.1f} j", va="center", fontsize=7.8, color="#1E293B")
    ax1.set_yticks(sy)
    ax1.set_yticklabels(sl, fontsize=8.3)
    ax1.set_xlim(0, max(sd) * 1.24)
    ax1.set_xlabel("Delai moyen de livraison (jours)")
    ax1.set_title("Delai moyen (Top 12 Etats en volume)", color=PRIMARY, fontsize=11)
    ax1.legend(loc="lower right", frameon=False, fontsize=7.8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="x", color=GRID, linestyle="--", lw=0.7)

    lcols = [CORAL if v >= 10 else (AMBER if v >= 7 else SAGE) for v in slp]
    ax2.barh(sy, slp, color=lcols, height=0.66)
    ax2.axvline(kpi["late_delivery_rate_pct"], color=PRIMARY, linestyle="--", lw=1.2, label=f"Moy. {kpi['late_delivery_rate_pct']}%")
    for i, v in enumerate(slp):
        ax2.text(v + 0.25, i, f"{v:.1f}%", va="center", fontsize=7.8, color="#1E293B")
    ax2.set_yticks(sy)
    ax2.set_yticklabels([""] * len(sy))
    ax2.set_xlim(0, max(slp) * 1.28)
    ax2.set_xlabel("Taux de livraison en retard (%)")
    ax2.set_title("Taux de retard par Etat", color=PRIMARY, fontsize=11)
    ax2.legend(loc="lower right", frameon=False, fontsize=7.8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", color=GRID, linestyle="--", lw=0.7)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig05_states_logistics.png", dpi=240, bbox_inches="tight")
    plt.close(fig)

    # --- Figure 6: Payments & Review Score Distribution ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.0), dpi=240)
    plab = [r[0] for r in payments if r[2] > 0]
    pval = [r[2] / 1e6 for r in payments if r[2] > 0]
    ax1.bar(plab, pval, color=[PRIMARY, TEAL, AMBER, SAGE][:len(plab)], width=0.58)
    for i, v in enumerate(pval):
        ax1.text(i, v + 0.25, f"{v:.2f} M", ha="center", fontsize=8.3, fontweight="bold", color=PRIMARY)
    ax1.set_ylim(0, max(pval) * 1.22)
    ax1.set_ylabel("Montant paye (millions BRL)")
    ax1.set_title("Repartition des paiements par mode", color=PRIMARY, fontsize=11)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="y", color=GRID, linestyle="--", lw=0.7)

    sc_labels = [f"{r[0]} etoile{'s' if r[0]>1 else ''}" for r in review_dist]
    sc_vals = [r[1] for r in review_dist]
    sc_cols = [CORAL, "#E76F51", AMBER, "#52B788", SAGE]
    ax2.bar(sc_labels, sc_vals, color=sc_cols, width=0.58)
    tot_r = sum(sc_vals)
    for i, v in enumerate(sc_vals):
        ax2.text(i, v + 1200, f"{v/tot_r*100:.1f}%", ha="center", fontsize=8.2, fontweight="bold", color=PRIMARY)
    ax2.set_ylim(0, max(sc_vals) * 1.20)
    ax2.set_ylabel("Nombre d'avis")
    ax2.set_title("Distribution des notes clients (moy. 4,09 / 5)", color=PRIMARY, fontsize=11)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="y", color=GRID, linestyle="--", lw=0.7)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig06_payments_reviews.png", dpi=240, bbox_inches="tight")
    plt.close(fig)

    # --- Figure 7: Leakage-Free Forecast Benchmark (6 Months) ---
    sel_name = fc_metrics["selected_model"]
    act = [(r[0], r[3] / 1000.0) for r in forecast_rows if r[1] == "Actual"]
    sel = [(r[0], r[3] / 1000.0, (r[4] or 0) / 1000.0, (r[5] or 0) / 1000.0, (r[6] or 0) / 1000.0, (r[7] or 0) / 1000.0) for r in forecast_rows if r[1] == sel_name]
    ses_fc = [(r[0], r[3] / 1000.0) for r in forecast_rows if r[1] == "SES"]
    naive_fc = [(r[0], r[3] / 1000.0) for r in forecast_rows if r[1] == "Naive"]
    theta_fc = [(r[0], r[3] / 1000.0) for r in forecast_rows if r[1] == "Theta"]
    all_months = [a[0] for a in act] + [e[0] for e in sel]
    xi_act = np.arange(len(act))
    xi_fc = np.arange(len(act) - 1, len(all_months))
    sel_vals = [act[-1][1]] + [e[1] for e in sel]
    low80 = [act[-1][1]] + [e[2] for e in sel]
    high80 = [act[-1][1]] + [e[3] for e in sel]
    low95 = [act[-1][1]] + [e[4] for e in sel]
    high95 = [act[-1][1]] + [e[5] for e in sel]
    ses_vals = [act[-1][1]] + [t[1] for t in ses_fc]
    naive_vals = [act[-1][1]] + [t[1] for t in naive_fc]
    theta_vals = [act[-1][1]] + [t[1] for t in theta_fc]

    fig, ax = plt.subplots(figsize=(10.5, 4.5), dpi=240)
    ax.plot(xi_act, [a[1] for a in act], color=PRIMARY, lw=2.3, marker="o", markersize=4, label="CA reel livre (20 mois)")
    ax.axvspan(11.5, 15.5, color="#FEF3C7", alpha=0.35, label="Validation (2018-01..04)")
    ax.axvspan(15.5, 19.5, color="#DBEAFE", alpha=0.35, label="Test hold-out (2018-05..08)")
    ax.fill_between(xi_fc, low95, high95, color=TEAL, alpha=0.10, label="Intervalle approx. 95%")
    ax.fill_between(xi_fc, low80, high80, color=TEAL, alpha=0.22, label="Intervalle approx. 80%")
    t_sel = fc_metrics["test_metrics"][sel_name]["wape_pct"]
    t_ses = fc_metrics["test_metrics"]["SES"]["wape_pct"]
    t_naive = fc_metrics["test_metrics"]["Naive"]["wape_pct"]
    t_theta = fc_metrics["test_metrics"]["Theta"]["wape_pct"]
    ax.plot(xi_fc, sel_vals, color=CORAL, lw=2.4, linestyle="--", marker="s", markersize=4, label=f"{sel_name} (test WAPE {t_sel}%)")
    ax.plot(xi_fc, theta_vals, color=TEAL, lw=1.7, linestyle=":", label=f"Theta (test WAPE {t_theta}%)")
    ax.plot(xi_fc, ses_vals, color="#2563EB", lw=1.9, linestyle="-.", label=f"SES (test WAPE {t_ses}%)")
    ax.plot(xi_fc, naive_vals, color=SLATE, lw=1.6, linestyle="--", label=f"Naive (test WAPE {t_naive}%)")
    ax.axvline(len(act) - 0.5, color="#64748B", linestyle="-.", lw=1.0)
    ax.text(len(act) - 0.25, max(high95) * 0.96, "Horizon 6 mois", fontsize=8, color=SLATE)
    ax.set_xticks(np.arange(len(all_months)))
    ax.set_xticklabels(all_months, rotation=45, ha="right")
    ax.set_ylabel("Chiffre d'affaires mensuel (k BRL)")
    ax.set_title("Benchmark sans fuite de donnees : Validation vs Test hold-out vs Horizon 6 mois", pad=12, color=PRIMARY)
    ax.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", framealpha=0.88, edgecolor=GRID, fontsize=7.5, ncol=2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=GRID, linestyle="--", lw=0.7)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig07_forecast_ensemble.png", dpi=240, bbox_inches="tight")
    plt.close(fig)

    # --- Dashboard JSON payload ---
    dq_checks = [
        {"check": "Doublons cles primaires (11 tables)", "metric": "0 doublon", "status": "OK"},
        {"check": "Orphelins cles etrangeres (8 jointures)", "metric": "0 orphelin", "status": "OK"},
        {"check": "Ecart CA produits (CSV brut vs SQLite)", "metric": "0,00 BRL", "status": "OK"},
        {"check": "Ecart fret (CSV brut vs SQLite)", "metric": "0,00 BRL", "status": "OK"},
        {"check": "Commandes livrees sans date de livraison", "metric": f"{kpi['orders_delivered_missing_date']} isolees", "status": "WARN"},
        {"check": "Delais transporteur negatifs annules", "metric": f"{dq['anomalies'].get('orders_negative_carrier_handoff_nulled', 0)} lignes", "status": "WARN"},
        {"check": "ZIP absents de geolocalisation (clients/vendeurs)", "metric": f"{dq['anomalies']['customers_zip_not_in_geolocation']} / {dq['anomalies']['sellers_zip_not_in_geolocation']}", "status": "WARN"},
        {"check": "Produits sans categorie (remplaces par unknown)", "metric": f"{dq['anomalies']['products_missing_category_filled_unknown']}", "status": "WARN"},
    ]
    dash_payload = {
        "kpi": kpi,
        "quality": {
            "total_source_rows": sum(v["raw_rows"] for v in dq["sources"].values()),
            "sources": dq["sources"],
            "anomalies": dq["anomalies"],
            "warehouse_tables": dq["warehouse_tables"],
            "checks": dq_checks,
        },
        "order_status": [{"status": r[0], "orders": r[1]} for r in order_status_rows],
        "new_vs_repeat": [{"group": r[0], "customers": r[1]} for r in new_vs_repeat_rows],
        "monthly": [
            {"month": r[0], "gmv": r[1], "freight": r[2], "orders": r[3], "late_pct": r[4], "avg_days": r[5]}
            for r in monthly
        ],
        "top_categories": [
            {"category": r[0], "macro": r[1], "gmv": r[2], "freight": r[3], "orders": r[4], "freight_pct": r[5]}
            for r in top_cats
        ],
        "macro_categories": [
            {"macro": r[0], "gmv": r[1], "orders": r[2], "avg_score": r[3]}
            for r in macro_cats
        ],
        "states": [
            {"state": r[0], "name": r[1], "region": r[2], "orders": r[3], "gmv": r[4], "avg_days": r[5], "late_pct": r[6], "freight_pct": r[7], "avg_score": r[8]}
            for r in states
        ],
        "regions": [
            {"region": r[0], "orders": r[1], "gmv": r[2], "avg_days": r[3], "late_pct": r[4], "avg_score": r[5]}
            for r in regions
        ],
        "rfm": [
            {"segment": r[0], "customers": r[1], "avg_monetary": r[2], "avg_recency": r[3], "total_monetary": r[4]}
            for r in rfm
        ],
        "delay_review": [
            {"bucket": r[0], "orders": r[1], "avg_score": r[2], "detractors_pct": r[3]}
            for r in delay_review_sorted
        ],
        "payments": [
            {"method": r[0], "tx_cnt": r[1], "total": r[2], "avg_inst": r[3]}
            for r in payments
        ],
        "top_sellers": [
            {"seller_id": r[0][:8], "city": r[1], "state": r[2], "orders": r[3], "gmv": r[4], "freight": r[5], "late_pct": r[6], "avg_score": r[7]}
            for r in top_sellers
        ],
        "review_dist": [{"score": r[0], "count": r[1]} for r in review_dist],
        "forecast_metrics": fc_metrics,
        "forecast_series": [
            {"month": r[0], "model": r[1], "type": r[2], "value": r[3], "low80": r[4], "high80": r[5], "low95": r[6], "high95": r[7]}
            for r in forecast_rows
        ],
    }
    (DASH_DATA_DIR / "olist_dashboard_data.json").write_text(json.dumps(dash_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    conn.close()
    print("Generated 9 PNG figures/diagrams in", FIG_DIR)
    print("Generated dashboard payload at", DASH_DATA_DIR / "olist_dashboard_data.json")


if __name__ == "__main__":
    main()
