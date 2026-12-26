#!/usr/bin/env python3
"""Compute summary metrics and generate report figures directly from data/raw/.

Mirrors the Power Query M cleaning logic in powerbi/power_query/*.pq so the
figures and report numbers match Power BI Desktop exactly.
"""

from __future__ import annotations

import csv
import pathlib
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
FIG_DIR = ROOT / "assets" / "figures"

NAVY = "#0F4C81"
TEAL = "#2B7A78"
CORAL = "#D9534F"
AMBER = "#E09F3E"
SLATE = "#64748B"
LIGHT = "#F5F7FA"
BORDER = "#CBD5E1"

MACRO_REGIONS = {
    "AC": "Nord", "AM": "Nord", "AP": "Nord", "PA": "Nord", "RO": "Nord", "RR": "Nord", "TO": "Nord",
    "AL": "Nord-Est", "BA": "Nord-Est", "CE": "Nord-Est", "MA": "Nord-Est", "PB": "Nord-Est",
    "PE": "Nord-Est", "PI": "Nord-Est", "RN": "Nord-Est", "SE": "Nord-Est",
    "DF": "Centre-Ouest", "GO": "Centre-Ouest", "MS": "Centre-Ouest", "MT": "Centre-Ouest",
    "ES": "Sud-Est", "MG": "Sud-Est", "RJ": "Sud-Est", "SP": "Sud-Est",
    "PR": "Sud", "RS": "Sud", "SC": "Sud",
}

PAY_LABELS = {
    "credit_card": "Carte de credit",
    "boleto": "Boleto bancaire",
    "voucher": "Bon d'achat",
    "debit_card": "Carte de debit",
    "not_defined": "Non defini",
}

BUCKET_ORDER = [
    "En avance (>3 j)",
    "A l'heure",
    "Retard 1-3 j",
    "Retard 4-7 j",
    "Retard 8-14 j",
    "Retard >14 j",
]


def read_raw(name: str) -> list[dict[str, str]]:
    with (RAW_DIR / name).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parse_dt(val: str) -> datetime | None:
    return datetime.strptime(val, "%Y-%m-%d %H:%M:%S") if val else None


def delay_bucket(delay_days: int) -> str:
    if delay_days < -3:
        return "En avance (>3 j)"
    if delay_days <= 0:
        return "A l'heure"
    if delay_days <= 3:
        return "Retard 1-3 j"
    if delay_days <= 7:
        return "Retard 4-7 j"
    if delay_days <= 14:
        return "Retard 8-14 j"
    return "Retard >14 j"


def load_data() -> dict:
    raw_files = [
        "olist_orders_dataset.csv",
        "olist_order_items_dataset.csv",
        "olist_customers_dataset.csv",
        "olist_products_dataset.csv",
        "olist_sellers_dataset.csv",
        "olist_order_payments_dataset.csv",
        "olist_order_reviews_dataset.csv",
        "olist_geolocation_dataset.csv",
        "product_category_name_translation.csv",
    ]
    source_stats = []
    total_raw_rows = 0
    for fname in raw_files:
        rows = read_raw(fname)
        cols = len(rows[0]) if rows else 0
        source_stats.append({"file": fname, "rows": len(rows), "cols": cols})
        total_raw_rows += len(rows)

    orders_raw = read_raw("olist_orders_dataset.csv")
    items_raw = read_raw("olist_order_items_dataset.csv")
    customers_raw = read_raw("olist_customers_dataset.csv")
    products_raw = read_raw("olist_products_dataset.csv")
    sellers_raw = read_raw("olist_sellers_dataset.csv")
    payments_raw = read_raw("olist_order_payments_dataset.csv")
    reviews_raw = read_raw("olist_order_reviews_dataset.csv")
    trans_raw = read_raw("product_category_name_translation.csv")

    trans = {r["product_category_name"]: r["product_category_name_english"] for r in trans_raw}
    trans.setdefault("pc_gamer", "pc_gamer")
    trans.setdefault("portateis_cozinha_e_preparadores_de_alimentos", "small_kitchen_appliances")

    products = {}
    null_cat = 0
    null_dims = 0
    for r in products_raw:
        cat_pt = r["product_category_name"].strip()
        if not cat_pt:
            cat_pt = "unknown"
            null_cat += 1
        if not r["product_weight_g"]:
            null_dims += 1
        cat_en = "unknown" if cat_pt == "unknown" else trans.get(cat_pt, cat_pt)
        products[r["product_id"]] = {"category_pt": cat_pt, "category_en": cat_en}

    customers = {}
    for r in customers_raw:
        st = r["customer_state"].strip().upper()
        customers[r["customer_id"]] = {
            "unique_id": r["customer_unique_id"],
            "city": r["customer_city"].strip().title(),
            "state": st,
            "region": MACRO_REGIONS.get(st, "Autre"),
        }

    orders = {}
    delivered_missing_date = 0
    status_counts = Counter()
    for r in orders_raw:
        oid = r["order_id"]
        st = r["order_status"]
        status_counts[st] += 1
        p_dt = parse_dt(r["order_purchase_timestamp"])
        d_dt = parse_dt(r["order_delivered_customer_date"])
        e_dt = parse_dt(r["order_estimated_delivery_date"])
        is_del_date = 1 if (st == "delivered" and d_dt is not None) else 0
        if st == "delivered" and d_dt is None:
            delivered_missing_date += 1
        deliv_days = round((d_dt - p_dt).total_seconds() / 86400.0, 2) if (is_del_date and d_dt >= p_dt) else None
        delay_d = (d_dt.date() - e_dt.date()).days if (is_del_date and e_dt is not None) else None
        orders[oid] = {
            "customer_id": r["customer_id"],
            "status": st,
            "ym": p_dt.strftime("%Y-%m"),
            "year": p_dt.year,
            "month": p_dt.month,
            "is_delivered_with_date": is_del_date,
            "delivery_days": deliv_days,
            "delay_days": delay_d,
            "is_late": 1 if (delay_d is not None and delay_d > 0) else 0,
            "bucket": delay_bucket(delay_d) if delay_d is not None else "Non livre",
        }

    rev_delivered = Decimal("0")
    freight_delivered = Decimal("0")
    items_delivered = 0
    active_sellers_del = set()
    active_products_del = set()
    monthly_rev = defaultdict(Decimal)
    cat_rev = defaultdict(Decimal)
    cat_freight = defaultdict(Decimal)

    for r in items_raw:
        o = orders[r["order_id"]]
        if o["status"] != "delivered":
            continue
        p = Decimal(r["price"])
        f = Decimal(r["freight_value"])
        rev_delivered += p
        freight_delivered += f
        items_delivered += 1
        active_sellers_del.add(r["seller_id"])
        active_products_del.add(r["product_id"])
        monthly_rev[o["ym"]] += p
        cat_en = products[r["product_id"]]["category_en"]
        cat_rev[cat_en] += p
        cat_freight[cat_en] += f

    cust_order_counts = Counter()
    cust_states = Counter()
    cust_regions = Counter()
    delivered_orders = 0
    deliv_days_list = []
    late_orders = 0
    late_delays = []
    state_orders = Counter()
    state_late = Counter()
    state_deliv_days = defaultdict(list)

    for oid, o in orders.items():
        if o["status"] == "delivered":
            delivered_orders += 1
            c = customers[o["customer_id"]]
            cust_order_counts[c["unique_id"]] += 1
            cust_states[c["state"]] += 1
            cust_regions[c["region"]] += 1
            if o["is_delivered_with_date"] == 1:
                state_orders[c["state"]] += 1
                if o["delivery_days"] is not None:
                    deliv_days_list.append(o["delivery_days"])
                    state_deliv_days[c["state"]].append(o["delivery_days"])
                if o["is_late"] == 1:
                    late_orders += 1
                    late_delays.append(o["delay_days"])
                    state_late[c["state"]] += 1

    unique_customers = len(cust_order_counts)
    repeat_customers = sum(1 for n in cust_order_counts.values() if n > 1)

    pay_by_type = defaultdict(Decimal)
    total_payments = Decimal("0")
    for r in payments_raw:
        v = Decimal(r["payment_value"])
        pay_by_type[r["payment_type"]] += v
        total_payments += v

    seen_reviews = set()
    review_scores = Counter()
    bucket_scores = defaultdict(list)
    null_title = 0
    null_msg = 0
    for r in reviews_raw:
        key = (r["review_id"], r["order_id"])
        if key in seen_reviews:
            continue
        seen_reviews.add(key)
        if not r["review_comment_title"].strip():
            null_title += 1
        if not r["review_comment_message"].strip():
            null_msg += 1
        sc = int(r["review_score"])
        review_scores[sc] += 1
        o = orders[r["order_id"]]
        if o["is_delivered_with_date"] == 1:
            bucket_scores[o["bucket"]].append(sc)

    total_reviews = sum(review_scores.values())
    avg_review = sum(s * c for s, c in review_scores.items()) / total_reviews
    total_orders_all = len(orders)
    canceled_orders = status_counts["canceled"]
    deliv_with_date = delivered_orders - delivered_missing_date
    yoy_2017 = sum(v for k, v in monthly_rev.items() if "2017-01" <= k <= "2017-08")
    yoy_2018 = sum(v for k, v in monthly_rev.items() if "2018-01" <= k <= "2018-08")

    return {
        "source_stats": source_stats,
        "total_raw_rows": total_raw_rows,
        "total_orders_all": total_orders_all,
        "delivered_orders": delivered_orders,
        "delivered_with_date": deliv_with_date,
        "delivered_missing_date": delivered_missing_date,
        "canceled_orders": canceled_orders,
        "cancellation_rate_pct": round(100.0 * canceled_orders / total_orders_all, 2),
        "revenue_brl": float(round(rev_delivered, 2)),
        "freight_brl": float(round(freight_delivered, 2)),
        "gross_order_value_brl": float(round(rev_delivered + freight_delivered, 2)),
        "freight_share_pct": round(100.0 * float(freight_delivered) / float(rev_delivered + freight_delivered), 2),
        "aov_brl": round(float(rev_delivered) / delivered_orders, 2),
        "items_sold": items_delivered,
        "active_sellers": len(active_sellers_del),
        "active_products": len(active_products_del),
        "total_sellers": len(sellers_raw),
        "total_products": len(products_raw),
        "unique_customers": unique_customers,
        "repeat_customers": repeat_customers,
        "repeat_rate_pct": round(100.0 * repeat_customers / unique_customers, 2),
        "rev_per_customer_brl": round(float(rev_delivered) / unique_customers, 2),
        "avg_delivery_days": round(sum(deliv_days_list) / len(deliv_days_list), 2),
        "late_orders": late_orders,
        "late_rate_pct": round(100.0 * late_orders / deliv_with_date, 2),
        "avg_delay_when_late": round(sum(late_delays) / len(late_delays), 2),
        "total_payments_brl": float(round(total_payments, 2)),
        "total_reviews": total_reviews,
        "avg_review_score": round(avg_review, 2),
        "yoy_jan_aug_pct": round(100.0 * float(yoy_2018 - yoy_2017) / float(yoy_2017), 2),
        "null_cat": null_cat,
        "null_dims": null_dims,
        "null_title": null_title,
        "null_msg": null_msg,
        "monthly_rev": {k: float(round(v, 2)) for k, v in sorted(monthly_rev.items())},
        "top_categories": [(k, float(round(v, 2))) for k, v in sorted(cat_rev.items(), key=lambda x: x[1], reverse=True)[:10]],
        "pay_by_type": {k: float(round(v, 2)) for k, v in sorted(pay_by_type.items(), key=lambda x: x[1], reverse=True)},
        "review_scores": dict(sorted(review_scores.items())),
        "bucket_scores": {b: (len(bucket_scores[b]), round(sum(bucket_scores[b]) / len(bucket_scores[b]), 2)) for b in BUCKET_ORDER if bucket_scores[b]},
        "state_logistics": sorted(
            [
                {
                    "state": st,
                    "orders": n,
                    "late_pct": round(100.0 * state_late[st] / n, 2),
                    "avg_days": round(sum(state_deliv_days[st]) / len(state_deliv_days[st]), 1),
                }
                for st, n in state_orders.items()
            ],
            key=lambda x: x["orders"],
            reverse=True,
        ),
        "cust_regions": dict(cust_regions.most_common()),
        "status_counts": dict(status_counts.most_common()),
    }


def draw_schema() -> None:
    fig, ax = plt.subplots(figsize=(12, 6.6), dpi=200)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.6)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(6.0, 6.28, "Modele dimensionnel en constellation (5 dimensions, 4 faits, 8 relations 1:*)", ha="center", va="center", fontsize=12.5, fontweight="bold", color=NAVY)

    def box(x, y, w, h, title, rows, header_color):
        rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08", linewidth=1.2, edgecolor=header_color, facecolor=LIGHT)
        ax.add_patch(rect)
        hdr = FancyBboxPatch((x, y + h - 0.36), w, 0.36, boxstyle="round,pad=0.04,rounding_size=0.08", linewidth=0, facecolor=header_color)
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 0.18, title, ha="center", va="center", fontsize=8.8, fontweight="bold", color="white")
        for idx, line in enumerate(rows):
            ax.text(x + 0.10, y + h - 0.56 - idx * 0.21, line, ha="left", va="center", fontsize=7.6, color="#1E293B")

    # Dimensions (navy / slate)
    box(0.4, 4.15, 2.25, 1.70, "Dim_Date (Time)", ["PK date_key", "year, quarter, month", "month_name, year_month", "day_of_week, is_weekend", "is_complete_month"], NAVY)
    box(0.4, 1.85, 2.25, 1.70, "Dim_Customer", ["PK customer_id", "customer_unique_id", "zip_code_prefix (5 car.)", "customer_city", "customer_state, macro_region"], NAVY)
    box(9.35, 4.25, 2.25, 1.50, "Dim_Product", ["PK product_id", "category_pt, category_en", "product_photos_qty", "weight, L/H/W, volume_cm3"], NAVY)
    box(9.35, 2.35, 2.25, 1.45, "Dim_Seller", ["PK seller_id", "zip_code_prefix (5 car.)", "seller_city", "seller_state, macro_region"], NAVY)
    box(9.35, 0.55, 2.25, 1.15, "Dim_Payment_Type", ["PK payment_type", "payment_label_fr"], NAVY)

    # Facts (teal)
    box(3.35, 2.65, 2.55, 2.15, "Fact_Orders", ["PK order_id", "FK customer_id, purchase_date", "order_status", "delivered_date, estimated_date", "delivery_days, delay_days", "is_delivered_with_date, is_late", "delay_bucket"], TEAL)
    box(6.45, 3.30, 2.35, 1.65, "Fact_Order_Items", ["PK order_id + order_item_id", "FK product_id, seller_id", "price, freight_value", "item_total"], TEAL)
    box(6.45, 1.35, 2.35, 1.45, "Fact_Payments", ["PK order_id + sequential", "FK payment_type", "payment_installments", "payment_value"], TEAL)
    box(3.35, 0.55, 2.55, 1.45, "Fact_Reviews", ["PK review_id + order_id", "FK order_id", "review_score (1-5)", "has_comment, review_date"], TEAL)

    def link(x1, y1, x2, y2, label=""):
        ax.plot([x1, x2], [y1, y2], color=SLATE, linewidth=1.25, zorder=1)
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.10, label, ha="center", va="center", fontsize=7.0, color=SLATE)

    link(2.69, 4.95, 3.31, 4.15, "1:*")
    link(2.69, 2.75, 3.31, 3.35, "1:*")
    link(5.94, 4.00, 6.41, 4.00, "1:*")
    link(8.84, 4.45, 9.31, 4.85, "*:1")
    link(8.84, 3.70, 9.31, 3.20, "*:1")
    link(5.94, 3.05, 6.41, 2.15, "1:*")
    link(8.84, 1.80, 9.31, 1.15, "*:1")
    link(4.62, 2.61, 4.62, 2.04, "1:*")

    ax.text(6.0, 0.18, "Toutes les relations sont actives, en filtrage unidirectionnel (Single), sans cycle ni ambiguite.", ha="center", va="center", fontsize=8.5, color=SLATE, style="italic")

    plt.tight_layout(pad=0.3)
    plt.savefig(FIG_DIR / "schema_constellation.png", dpi=200, bbox_inches="tight")
    plt.close()


def generate_all(summary: dict | None = None) -> dict:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    for old in ["fig01_monthly_gmv.png", "fig05_states_logistics.png", "fig06_payments_reviews.png"]:
        p = FIG_DIR / old
        if p.exists():
            p.unlink()

    if summary is None:
        summary = load_data()

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})

    # Schema
    draw_schema()

    # Fig 01: Monthly Revenue
    months = [m for m in summary["monthly_rev"].keys() if m >= "2017-01" and m <= "2018-08"]
    vals = [summary["monthly_rev"][m] / 1_000.0 for m in months]
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=180)
    ax.plot(months, vals, color=NAVY, linewidth=2.4, marker="o", markersize=4.5)
    ax.fill_between(months, vals, color=NAVY, alpha=0.10)
    ax.set_title("Evolution mensuelle du chiffre d'affaires livre (janv. 2017 - aout 2018)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_ylabel("Milliers de BRL")
    ax.grid(axis="y", color="#E2E8F0", linewidth=0.8)
    ax.tick_params(axis="x", rotation=45, labelsize=8.5)
    if "2017-11" in months:
        idx = months.index("2017-11")
        ax.annotate(f"Black Friday\n{vals[idx]:.0f} k BRL", xy=(idx, vals[idx]), xytext=(idx - 2.2, vals[idx] + 85),
                    arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.2), fontsize=8.2, color=CORAL, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig01_monthly_revenue.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 02: Top 10 Categories
    cats = summary["top_categories"][::-1]
    labels = [c[0].replace("_", " ") for c in cats]
    cvals = [c[1] / 1_000.0 for c in cats]
    fig, ax = plt.subplots(figsize=(9.5, 4.6), dpi=180)
    bars = ax.barh(labels, cvals, color=TEAL, height=0.66)
    ax.set_title("Top 10 categories de produits par chiffre d'affaires livre (k BRL)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Milliers de BRL")
    ax.grid(axis="x", color="#E2E8F0", linewidth=0.8)
    for bar, v in zip(bars, cvals):
        ax.text(v + 18, bar.get_y() + bar.get_height() / 2, f"{v:,.0f} k", va="center", fontsize=8.2, color="#1E293B")
    ax.set_xlim(0, max(cvals) * 1.16)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig02_top_categories.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 03: Delay Bucket vs Avg Review Score
    blabels = list(summary["bucket_scores"].keys())
    bcounts = [summary["bucket_scores"][b][0] for b in blabels]
    bscores = [summary["bucket_scores"][b][1] for b in blabels]
    colors = [TEAL if s >= 4.0 else AMBER if s >= 3.0 else CORAL for s in bscores]
    fig, ax = plt.subplots(figsize=(9.5, 4.3), dpi=180)
    bars = ax.bar(blabels, bscores, color=colors, width=0.62)
    ax.set_ylim(0, 5.1)
    ax.axhline(summary["avg_review_score"], color=SLATE, linestyle="--", linewidth=1.1, label=f"Moyenne globale ({summary['avg_review_score']:.2f}/5)")
    ax.set_title("Note moyenne des avis selon le delai de livraison", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_ylabel("Note moyenne (/ 5)")
    ax.grid(axis="y", color="#E2E8F0", linewidth=0.8)
    ax.legend(frameon=False, fontsize=8.5)
    for bar, s, n in zip(bars, bscores, bcounts):
        ax.text(bar.get_x() + bar.get_width() / 2, s + 0.12, f"{s:.2f}\n(n={n:,})", ha="center", va="bottom", fontsize=7.8, color="#1E293B")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig03_delay_vs_review.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 04: Top 12 States - Late Delivery Rate %
    top_st = summary["state_logistics"][:12][::-1]
    slabels = [f"{r['state']} ({r['orders']:,})" for r in top_st]
    srate = [r["late_pct"] for r in top_st]
    scol = [CORAL if v > 8 else AMBER if v > 6 else TEAL for v in srate]
    fig, ax = plt.subplots(figsize=(9.5, 4.7), dpi=180)
    bars = ax.barh(slabels, srate, color=scol, height=0.66)
    ax.axvline(summary["late_rate_pct"], color=NAVY, linestyle="--", linewidth=1.1, label=f"Moyenne Bresil ({summary['late_rate_pct']:.2f} %)")
    ax.set_title("Taux de retard de livraison des 12 principaux Etats (nb commandes)", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Taux de retard (%)")
    ax.grid(axis="x", color="#E2E8F0", linewidth=0.8)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    for bar, v in zip(bars, srate):
        ax.text(v + 0.25, bar.get_y() + bar.get_height() / 2, f"{v:.1f} %", va="center", fontsize=8.2, color="#1E293B")
    ax.set_xlim(0, max(srate) * 1.18)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig04_states_logistics.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 05: Payment Types & Review Score Distribution
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.1), dpi=180)
    p_items = [(PAY_LABELS.get(k, k), v / 1_000_000.0) for k, v in summary["pay_by_type"].items() if v > 1000]
    ax1.barh([x[0] for x in p_items][::-1], [x[1] for x in p_items][::-1], color=NAVY, height=0.58)
    ax1.set_title("Paiements par mode (M BRL)", fontsize=10.5, fontweight="bold", color=NAVY, pad=8)
    ax1.grid(axis="x", color="#E2E8F0", linewidth=0.8)
    for i, (_, v) in enumerate(p_items[::-1]):
        ax1.text(v + 0.2, i, f"{v:.2f} M", va="center", fontsize=8.2)
    ax1.set_xlim(0, max(x[1] for x in p_items) * 1.24)

    r_keys = [1, 2, 3, 4, 5]
    r_vals = [100.0 * summary["review_scores"].get(k, 0) / summary["total_reviews"] for k in r_keys]
    r_cols = [CORAL, CORAL, AMBER, TEAL, TEAL]
    bars = ax2.bar([f"{k} et." for k in r_keys], r_vals, color=r_cols, width=0.6)
    ax2.set_title("Repartition des notes d'avis (%)", fontsize=10.5, fontweight="bold", color=NAVY, pad=8)
    ax2.set_ylim(0, 72)
    ax2.grid(axis="y", color="#E2E8F0", linewidth=0.8)
    for bar, v in zip(bars, r_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 1.2, f"{v:.1f} %", ha="center", fontsize=8.2)

    plt.tight_layout(w_pad=2.5)
    plt.savefig(FIG_DIR / "fig05_payments_reviews.png", dpi=180, bbox_inches="tight")
    plt.close()

    return summary


if __name__ == "__main__":
    s = generate_all()
    print(
        f"Generated 6 figures in {FIG_DIR}. "
        f"GMV={s['revenue_brl']:,.2f} BRL, Orders={s['delivered_orders']:,}, "
        f"Late={s['late_rate_pct']:.2f}%, Review={s['avg_review_score']:.2f}/5"
    )
