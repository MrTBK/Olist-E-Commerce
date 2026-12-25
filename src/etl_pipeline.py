#!/usr/bin/env python3
"""ETL pipeline for the Olist Brazilian E-Commerce dataset.

Reads raw CSVs from data/raw/, profiles anomalies, cleans and transforms
into a Fact Constellation schema under data/warehouse/ (UTF-8 CSV without BOM
plus SQLite warehouse olist_dw.sqlite), and writes data_quality_report.json.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import sqlite3
import unicodedata
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
WH_DIR = ROOT / "data" / "warehouse"
DB_PATH = WH_DIR / "olist_dw.sqlite"

STATE_REGION = {
    "SP": ("Sao Paulo", "Sudeste"),
    "RJ": ("Rio de Janeiro", "Sudeste"),
    "MG": ("Minas Gerais", "Sudeste"),
    "ES": ("Espirito Santo", "Sudeste"),
    "PR": ("Parana", "Sul"),
    "SC": ("Santa Catarina", "Sul"),
    "RS": ("Rio Grande do Sul", "Sul"),
    "BA": ("Bahia", "Nordeste"),
    "PE": ("Pernambuco", "Nordeste"),
    "CE": ("Ceara", "Nordeste"),
    "RN": ("Rio Grande do Norte", "Nordeste"),
    "PB": ("Paraiba", "Nordeste"),
    "AL": ("Alagoas", "Nordeste"),
    "SE": ("Sergipe", "Nordeste"),
    "MA": ("Maranhao", "Nordeste"),
    "PI": ("Piaui", "Nordeste"),
    "DF": ("Distrito Federal", "Centro-Oeste"),
    "GO": ("Goias", "Centro-Oeste"),
    "MT": ("Mato Grosso", "Centro-Oeste"),
    "MS": ("Mato Grosso do Sul", "Centro-Oeste"),
    "AM": ("Amazonas", "Norte"),
    "PA": ("Para", "Norte"),
    "RO": ("Rondonia", "Norte"),
    "TO": ("Tocantins", "Norte"),
    "AC": ("Acre", "Norte"),
    "AP": ("Amapa", "Norte"),
    "RR": ("Roraima", "Norte"),
}

# Two Portuguese category names missing from the official translation CSV.
EXTRA_CATEGORY_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "small_kitchen_appliances",
}

MACRO_CATEGORY_FR = {
    "health_beauty": "Sante et beaute",
    "perfumery": "Sante et beaute",
    "diapers_and_hygiene": "Sante et beaute",
    "watches_gifts": "Mode et cadeaux",
    "fashion_bags_accessories": "Mode et cadeaux",
    "fashion_shoes": "Mode et cadeaux",
    "fashion_male_clothing": "Mode et cadeaux",
    "fashion_female_clothing": "Mode et cadeaux",
    "fashion_underwear_beach": "Mode et cadeaux",
    "fashion_childrens_clothes": "Mode et cadeaux",
    "fashion_sport": "Mode et cadeaux",
    "luggage_accessories": "Mode et cadeaux",
    "bed_bath_table": "Maison et deco",
    "furniture_decor": "Maison et deco",
    "housewares": "Maison et deco",
    "furniture_living_room": "Maison et deco",
    "furniture_bedroom": "Maison et deco",
    "furniture_mattress_and_upholstery": "Maison et deco",
    "office_furniture": "Maison et deco",
    "home_confort": "Maison et deco",
    "home_comfort_2": "Maison et deco",
    "home_construction": "Maison et deco",
    "home_appliances": "Electromenager",
    "home_appliances_2": "Electromenager",
    "small_appliances": "Electromenager",
    "small_appliances_home_oven_and_coffee": "Electromenager",
    "small_kitchen_appliances": "Electromenager",
    "air_conditioning": "Electromenager",
    "kitchen_dining_laundry_garden_furniture": "Maison et deco",
    "computers_accessories": "Tech et electronique",
    "telephony": "Tech et electronique",
    "fixed_telephony": "Tech et electronique",
    "electronics": "Tech et electronique",
    "audio": "Tech et electronique",
    "computers": "Tech et electronique",
    "tablets_printing_image": "Tech et electronique",
    "consoles_games": "Tech et electronique",
    "pc_gamer": "Tech et electronique",
    "cine_photo": "Tech et electronique",
    "cds_dvds_musicals": "Culture et loisirs",
    "dvds_blu_ray": "Culture et loisirs",
    "music": "Culture et loisirs",
    "musical_instruments": "Culture et loisirs",
    "books_general_interest": "Culture et loisirs",
    "books_technical": "Culture et loisirs",
    "books_imported": "Culture et loisirs",
    "art": "Culture et loisirs",
    "arts_and_craftmanship": "Culture et loisirs",
    "stationery": "Culture et loisirs",
    "toys": "Enfants et bebe",
    "baby": "Enfants et bebe",
    "cool_stuff": "Culture et loisirs",
    "sports_leisure": "Sport et auto",
    "auto": "Sport et auto",
    "garden_tools": "Bricolage et jardin",
    "construction_tools_construction": "Bricolage et jardin",
    "construction_tools_lights": "Bricolage et jardin",
    "construction_tools_safety": "Bricolage et jardin",
    "costruction_tools_tools": "Bricolage et jardin",
    "costruction_tools_garden": "Bricolage et jardin",
    "signaling_and_security": "Bricolage et jardin",
    "pet_shop": "Animalerie",
    "food": "Alimentation et boissons",
    "food_drink": "Alimentation et boissons",
    "drinks": "Alimentation et boissons",
    "la_cuisine": "Alimentation et boissons",
    "market_place": "Autres",
    "agro_industry_and_commerce": "B2B et industrie",
    "industry_commerce_and_business": "B2B et industrie",
    "flowers": "Maison et deco",
    "party_supplies": "Culture et loisirs",
    "christmas_supplies": "Maison et deco",
    "security_and_services": "Autres",
    "unknown": "Non categorise",
}

PAYMENT_LABELS = {
    "credit_card": ("Carte de credit", "Credit Card"),
    "boleto": ("Boleto bancaire", "Boleto"),
    "voucher": ("Bon d'achat", "Voucher"),
    "debit_card": ("Carte de debit", "Debit Card"),
    "not_defined": ("Non defini", "Not Defined"),
}

MONTH_NAMES_FR = [
    "", "Janvier", "Fevrier", "Mars", "Avril", "Mai", "Juin",
    "Juillet", "Aout", "Septembre", "Octobre", "Novembre", "Decembre",
]
MONTH_SHORT_FR = [
    "", "Jan", "Fev", "Mar", "Avr", "Mai", "Juin",
    "Juil", "Aout", "Sep", "Oct", "Nov", "Dec",
]
DAY_NAMES_FR = [
    "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche",
]


def clean_city(name: str) -> str:
    raw = name.strip().lower()
    normalized = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    return " ".join(part.capitalize() for part in normalized.split())


def pad_zip(val: str) -> str:
    return val.strip().zfill(5)


def parse_dt(val: str) -> dt.datetime | None:
    s = val.strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def parse_float(val: str, default: float = 0.0) -> float:
    s = val.strip()
    if not s:
        return default
    return float(s)


def parse_int(val: str, default: int = 0) -> int:
    s = val.strip()
    if not s:
        return default
    return int(float(s))


def read_csv(name: str) -> list[dict[str, str]]:
    path = RAW_DIR / name
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(name: str, fieldnames: list[str], rows: list[dict]) -> pathlib.Path:
    WH_DIR.mkdir(parents=True, exist_ok=True)
    path = WH_DIR / name
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    return path


def delay_bucket(delay_days: float | None, is_delivered: bool) -> str:
    if not is_delivered or delay_days is None:
        return "Non livree"
    if delay_days <= -7:
        return "Tres en avance (>7j)"
    if delay_days <= 0:
        return "A l'heure (0 a -7j)"
    if delay_days <= 3:
        return "Retard leger (1-3j)"
    if delay_days <= 7:
        return "Retard modere (4-7j)"
    if delay_days <= 14:
        return "Retard eleve (8-14j)"
    return "Retard critique (>14j)"


def quintile_scores(values: list[float], reverse: bool = False) -> dict[int, int]:
    """Assign 1-5 quintile scores by rank (5 = best)."""
    n = len(values)
    if n == 0:
        return {}
    indexed = sorted(enumerate(values), key=lambda x: x[1], reverse=reverse)
    scores: dict[int, int] = {}
    for rank, (idx, _) in enumerate(indexed):
        # reverse=True means lowest values are best (e.g. Recency)
        q = int(rank * 5 / n) + 1
        scores[idx] = min(5, max(1, q))
    return scores


def rfm_segment(r: int, f: int, m: int) -> str:
    if f >= 2 and r >= 4 and m >= 4:
        return "Champions"
    if f >= 2 and r >= 3:
        return "Clients fideles"
    if f >= 2 and r <= 2:
        return "A risque (recurrents)"
    if r >= 4 and m >= 4:
        return "Gros acheteurs recents"
    if r >= 4:
        return "Nouveaux / Recents"
    if r == 3:
        return "Potentiel a activer"
    if r <= 2 and m >= 4:
        return "Anciens forts paniers"
    return "Inactifs / Occasionnels"


def main() -> None:
    WH_DIR.mkdir(parents=True, exist_ok=True)
    quality: dict = {"sources": {}, "transformations": {}, "anomalies": {}}

    # 1. Load all raw CSVs
    raw_customers = read_csv("olist_customers_dataset.csv")
    raw_geo = read_csv("olist_geolocation_dataset.csv")
    raw_items = read_csv("olist_order_items_dataset.csv")
    raw_payments = read_csv("olist_order_payments_dataset.csv")
    raw_reviews = read_csv("olist_order_reviews_dataset.csv")
    raw_orders = read_csv("olist_orders_dataset.csv")
    raw_products = read_csv("olist_products_dataset.csv")
    raw_sellers = read_csv("olist_sellers_dataset.csv")
    raw_cat_trans = read_csv("product_category_name_translation.csv")

    for label, rows in [
        ("olist_orders_dataset.csv", raw_orders),
        ("olist_order_items_dataset.csv", raw_items),
        ("olist_customers_dataset.csv", raw_customers),
        ("olist_products_dataset.csv", raw_products),
        ("olist_sellers_dataset.csv", raw_sellers),
        ("olist_order_payments_dataset.csv", raw_payments),
        ("olist_order_reviews_dataset.csv", raw_reviews),
        ("olist_geolocation_dataset.csv", raw_geo),
        ("product_category_name_translation.csv", raw_cat_trans),
    ]:
        quality["sources"][label] = {
            "raw_rows": len(rows),
            "columns": list(rows[0].keys()) if rows else [],
            "col_count": len(rows[0]) if rows else 0,
        }

    # 2. Category translation map
    cat_map = {r["product_category_name"].strip(): r["product_category_name_english"].strip() for r in raw_cat_trans}
    cat_map.update(EXTRA_CATEGORY_TRANSLATIONS)

    # 3. Geolocation deduplication & Brazilian bounding-box filter
    geo_buckets: dict[str, dict] = defaultdict(lambda: {"lats": [], "lngs": [], "cities": Counter(), "states": Counter()})
    geo_out_of_bounds = 0
    geo_exact_seen = set()
    geo_exact_dupes = 0
    for r in raw_geo:
        key = (r["geolocation_zip_code_prefix"], r["geolocation_lat"], r["geolocation_lng"], r["geolocation_city"], r["geolocation_state"])
        if key in geo_exact_seen:
            geo_exact_dupes += 1
            continue
        geo_exact_seen.add(key)
        lat = parse_float(r["geolocation_lat"])
        lng = parse_float(r["geolocation_lng"])
        if not (-34.0 <= lat <= 5.5 and -74.5 <= lng <= -34.0):
            geo_out_of_bounds += 1
            continue
        z = pad_zip(r["geolocation_zip_code_prefix"])
        b = geo_buckets[z]
        b["lats"].append(lat)
        b["lngs"].append(lng)
        b["cities"][clean_city(r["geolocation_city"])] += 1
        b["states"][r["geolocation_state"].strip().upper()] += 1

    dim_geography: list[dict] = []
    geo_lookup: dict[str, tuple[float, float, str, str]] = {}
    for z in sorted(geo_buckets.keys()):
        b = geo_buckets[z]
        lat_avg = round(sum(b["lats"]) / len(b["lats"]), 5)
        lng_avg = round(sum(b["lngs"]) / len(b["lngs"]), 5)
        city = b["cities"].most_common(1)[0][0]
        state = b["states"].most_common(1)[0][0]
        state_name, region = STATE_REGION.get(state, (state, "Autre"))
        dim_geography.append({
            "zip_code_prefix": z,
            "latitude": lat_avg,
            "longitude": lng_avg,
            "city": city,
            "state": state,
            "state_name": state_name,
            "macro_region": region,
        })
        geo_lookup[z] = (lat_avg, lng_avg, city, state)

    quality["anomalies"]["geolocation_exact_duplicates_removed"] = geo_exact_dupes
    quality["anomalies"]["geolocation_out_of_brazil_bounds_removed"] = geo_out_of_bounds
    quality["transformations"]["dim_geography_centroids"] = len(dim_geography)

    # 4. Products dimension
    dim_product: list[dict] = []
    missing_cat = 0
    unmapped_cat = 0
    missing_dims = 0
    for r in raw_products:
        pid = r["product_id"].strip()
        pt_cat = r["product_category_name"].strip()
        if not pt_cat:
            missing_cat += 1
            pt_cat = "unknown"
            en_cat = "unknown"
        else:
            en_cat = cat_map.get(pt_cat)
            if en_cat is None:
                unmapped_cat += 1
                en_cat = pt_cat
        macro_fr = MACRO_CATEGORY_FR.get(en_cat, "Autres")
        w_raw = r["product_weight_g"].strip()
        l_raw = r["product_length_cm"].strip()
        h_raw = r["product_height_cm"].strip()
        wd_raw = r["product_width_cm"].strip()
        if not (w_raw and l_raw and h_raw and wd_raw):
            missing_dims += 1
        weight_g = parse_float(w_raw, 0.0)
        length_cm = parse_float(l_raw, 0.0)
        height_cm = parse_float(h_raw, 0.0)
        width_cm = parse_float(wd_raw, 0.0)
        volume_cm3 = round(length_cm * height_cm * width_cm, 1)
        dim_product.append({
            "product_id": pid,
            "category_pt": pt_cat,
            "category_en": en_cat,
            "macro_category_fr": macro_fr,
            "product_name_length": parse_int(r["product_name_lenght"], 0),
            "product_description_length": parse_int(r["product_description_lenght"], 0),
            "product_photos_qty": parse_int(r["product_photos_qty"], 0),
            "product_weight_g": round(weight_g, 1),
            "product_length_cm": round(length_cm, 1),
            "product_height_cm": round(height_cm, 1),
            "product_width_cm": round(width_cm, 1),
            "product_volume_cm3": volume_cm3,
        })

    quality["anomalies"]["products_missing_category_filled_unknown"] = missing_cat
    quality["anomalies"]["products_unmapped_category_kept"] = unmapped_cat
    quality["anomalies"]["products_missing_dimensions_filled_zero"] = missing_dims

    # 5. Sellers dimension
    dim_seller: list[dict] = []
    for r in raw_sellers:
        z = pad_zip(r["seller_zip_code_prefix"])
        st = r["seller_state"].strip().upper()
        st_name, region = STATE_REGION.get(st, (st, "Autre"))
        dim_seller.append({
            "seller_id": r["seller_id"].strip(),
            "zip_code_prefix": z,
            "seller_city": clean_city(r["seller_city"]),
            "seller_state": st,
            "seller_state_name": st_name,
            "seller_macro_region": region,
        })

    # 6. Payment type dimension
    pay_types_seen = sorted({r["payment_type"].strip() for r in raw_payments})
    dim_payment_type = [
        {
            "payment_type": pt,
            "payment_label_fr": PAYMENT_LABELS.get(pt, (pt, pt))[0],
            "payment_label_en": PAYMENT_LABELS.get(pt, (pt, pt))[1],
        }
        for pt in pay_types_seen
    ]

    # 7. Orders fact
    order_customer_map: dict[str, str] = {}
    fact_orders: list[dict] = []
    negative_delivery = 0
    negative_carrier_handoff = 0
    missing_approved = 0
    missing_carrier = 0
    missing_delivered = 0
    status_counts = Counter()
    min_purchase_date: dt.date | None = None
    max_purchase_date: dt.date | None = None

    for r in raw_orders:
        oid = r["order_id"].strip()
        cid = r["customer_id"].strip()
        status = r["order_status"].strip()
        status_counts[status] += 1
        order_customer_map[oid] = cid

        p_dt = parse_dt(r["order_purchase_timestamp"])
        a_dt = parse_dt(r["order_approved_at"])
        c_dt = parse_dt(r["order_delivered_carrier_date"])
        d_dt = parse_dt(r["order_delivered_customer_date"])
        e_dt = parse_dt(r["order_estimated_delivery_date"])

        if a_dt is None:
            missing_approved += 1
        if c_dt is None:
            missing_carrier += 1
        if d_dt is None:
            missing_delivered += 1

        if p_dt:
            pd_date = p_dt.date()
            if min_purchase_date is None or pd_date < min_purchase_date:
                min_purchase_date = pd_date
            if max_purchase_date is None or pd_date > max_purchase_date:
                max_purchase_date = pd_date

        approval_hours = round((a_dt - p_dt).total_seconds() / 3600.0, 2) if (p_dt and a_dt) else ""
        carrier_days: float | str = round((c_dt - a_dt).total_seconds() / 86400.0, 2) if (a_dt and c_dt) else ""
        if isinstance(carrier_days, float) and carrier_days < 0:
            negative_carrier_handoff += 1
            carrier_days = ""
        delivery_days_num: float | None = None
        estimated_days_num: float | None = None
        delay_days_num: float | None = None
        is_delivered = status == "delivered" and d_dt is not None and p_dt is not None
        is_late = 0

        if p_dt and e_dt:
            estimated_days_num = round((e_dt - p_dt).total_seconds() / 86400.0, 2)
        if is_delivered and p_dt and d_dt:
            delivery_days_num = round((d_dt - p_dt).total_seconds() / 86400.0, 2)
            if delivery_days_num < 0:
                negative_delivery += 1
                delivery_days_num = None
        if is_delivered and d_dt and e_dt:
            # Late if delivered strictly after the end of estimated delivery date (or timestamp)
            delay_days_num = round((d_dt.date() - e_dt.date()).days, 0)
            is_late = 1 if delay_days_num > 0 else 0

        fact_orders.append({
            "order_id": oid,
            "customer_id": cid,
            "order_status": status,
            "purchase_date": p_dt.date().isoformat() if p_dt else "",
            "purchase_timestamp": p_dt.strftime("%Y-%m-%d %H:%M:%S") if p_dt else "",
            "approved_date": a_dt.date().isoformat() if a_dt else "",
            "carrier_date": c_dt.date().isoformat() if c_dt else "",
            "delivered_date": d_dt.date().isoformat() if d_dt else "",
            "estimated_date": e_dt.date().isoformat() if e_dt else "",
            "order_year_month": p_dt.strftime("%Y-%m") if p_dt else "",
            "approval_hours": approval_hours,
            "carrier_handoff_days": carrier_days,
            "delivery_days": delivery_days_num if delivery_days_num is not None else "",
            "estimated_days": estimated_days_num if estimated_days_num is not None else "",
            "delay_days": int(delay_days_num) if delay_days_num is not None else "",
            "is_delivered": 1 if is_delivered else 0,
            "is_late": is_late,
            "delay_bucket": delay_bucket(delay_days_num, is_delivered),
        })

    quality["anomalies"]["orders_missing_approved_at"] = missing_approved
    quality["anomalies"]["orders_missing_carrier_date"] = missing_carrier
    quality["anomalies"]["orders_missing_delivered_date"] = missing_delivered
    quality["anomalies"]["orders_negative_delivery_duration_nulled"] = negative_delivery
    quality["anomalies"]["orders_negative_carrier_handoff_nulled"] = negative_carrier_handoff
    quality["transformations"]["order_status_distribution"] = dict(status_counts)
    quality["transformations"]["order_date_range"] = [
        min_purchase_date.isoformat() if min_purchase_date else "",
        max_purchase_date.isoformat() if max_purchase_date else "",
    ]

    # 8. Order items fact (linked with order purchase_date & status for direct slicing)
    order_meta = {o["order_id"]: (o["purchase_date"], o["customer_id"], o["order_status"]) for o in fact_orders}
    fact_order_items: list[dict] = []
    invalid_price = 0
    for r in raw_items:
        oid = r["order_id"].strip()
        price = parse_float(r["price"])
        freight = parse_float(r["freight_value"])
        if price <= 0 or freight < 0:
            invalid_price += 1
        p_date, cid, o_status = order_meta.get(oid, ("", "", ""))
        fact_order_items.append({
            "order_id": oid,
            "order_item_id": parse_int(r["order_item_id"]),
            "product_id": r["product_id"].strip(),
            "seller_id": r["seller_id"].strip(),
            "customer_id": cid,
            "purchase_date": p_date,
            "order_status": o_status,
            "shipping_limit_date": r["shipping_limit_date"].strip()[:10],
            "price": round(price, 2),
            "freight_value": round(freight, 2),
            "item_total": round(price + freight, 2),
        })
    quality["anomalies"]["order_items_nonpositive_price_or_negative_freight"] = invalid_price

    # 9. Payments fact
    fact_payments: list[dict] = []
    zero_payment = 0
    for r in raw_payments:
        oid = r["order_id"].strip()
        val = parse_float(r["payment_value"])
        if val <= 0:
            zero_payment += 1
        p_date, cid, o_status = order_meta.get(oid, ("", "", ""))
        fact_payments.append({
            "order_id": oid,
            "payment_sequential": parse_int(r["payment_sequential"]),
            "customer_id": cid,
            "purchase_date": p_date,
            "order_status": o_status,
            "payment_type": r["payment_type"].strip(),
            "payment_installments": max(1, parse_int(r["payment_installments"], 1)),
            "payment_value": round(val, 2),
        })
    quality["anomalies"]["payments_zero_or_negative_value"] = zero_payment

    # 10. Reviews fact (deduplicate by review_id keeping latest answer timestamp)
    review_by_key: dict[tuple[str, str], dict] = {}
    review_dupes = 0
    review_id_collisions = Counter(r["review_id"].strip() for r in raw_reviews)
    for r in raw_reviews:
        rid = r["review_id"].strip()
        oid = r["order_id"].strip()
        ans_dt = parse_dt(r["review_answer_timestamp"])
        cre_dt = parse_dt(r["review_creation_date"])
        k = (rid, oid)
        if k in review_by_key:
            review_dupes += 1
            prev_ans = review_by_key[k]["_ans_dt"]
            if ans_dt and (not prev_ans or ans_dt > prev_ans):
                pass
            else:
                continue
        p_date, cid, o_status = order_meta.get(oid, ("", "", ""))
        msg = r["review_comment_message"].strip()
        title = r["review_comment_title"].strip()
        resp_days = round((ans_dt - cre_dt).total_seconds() / 86400.0, 2) if (ans_dt and cre_dt and ans_dt >= cre_dt) else ""
        review_by_key[k] = {
            "review_id": rid,
            "order_id": oid,
            "customer_id": cid,
            "purchase_date": p_date,
            "order_status": o_status,
            "review_score": parse_int(r["review_score"]),
            "has_comment_title": 1 if title else 0,
            "has_comment_message": 1 if msg else 0,
            "comment_length": len(msg),
            "review_creation_date": cre_dt.date().isoformat() if cre_dt else "",
            "review_answer_date": ans_dt.date().isoformat() if ans_dt else "",
            "response_days": resp_days,
            "_ans_dt": ans_dt,
        }
    fact_reviews = [{k: v for k, v in row.items() if k != "_ans_dt"} for row in review_by_key.values()]
    quality["anomalies"]["reviews_duplicate_pairs_removed"] = review_dupes
    quality["anomalies"]["reviews_shared_id_across_multiple_orders"] = sum(1 for c in review_id_collisions.values() if c > 1)

    # 11. Customer RFM segmentation (from delivered orders & item totals)
    cid_to_uid = {r["customer_id"].strip(): r["customer_unique_id"].strip() for r in raw_customers}
    uid_last_date: dict[str, dt.date] = {}
    uid_orders: dict[str, set[str]] = defaultdict(set)
    uid_monetary: dict[str, float] = defaultdict(float)

    for o in fact_orders:
        if o["order_status"] == "delivered" and o["purchase_date"]:
            uid = cid_to_uid.get(o["customer_id"])
            if not uid:
                continue
            d = dt.date.fromisoformat(o["purchase_date"])
            if uid not in uid_last_date or d > uid_last_date[uid]:
                uid_last_date[uid] = d
            uid_orders[uid].add(o["order_id"])

    for it in fact_order_items:
        if it["order_status"] == "delivered":
            uid = cid_to_uid.get(it["customer_id"])
            if uid:
                uid_monetary[uid] += it["price"]

    ref_date = (max(uid_last_date.values()) + dt.timedelta(days=1)) if uid_last_date else dt.date(2018, 9, 1)
    uids = sorted(uid_orders.keys())
    recencies = [(ref_date - uid_last_date[u]).days for u in uids]
    monetaries = [uid_monetary[u] for u in uids]
    r_scores = quintile_scores(recencies, reverse=True)
    m_scores = quintile_scores(monetaries, reverse=False)

    uid_rfm: dict[str, tuple[int, int, float, int, int, int, str]] = {}
    for idx, u in enumerate(uids):
        rec = recencies[idx]
        freq = len(uid_orders[u])
        mon = round(monetaries[idx], 2)
        rs = r_scores[idx]
        # Olist has ~3% repeat buyers, so frequency score maps cleanly: 1->1, 2->4, >=3->5
        fs = 1 if freq == 1 else (4 if freq == 2 else 5)
        ms = m_scores[idx]
        seg = rfm_segment(rs, fs, ms)
        uid_rfm[u] = (rec, freq, mon, rs, fs, ms, seg)

    dim_customer: list[dict] = []
    for r in raw_customers:
        cid = r["customer_id"].strip()
        uid = r["customer_unique_id"].strip()
        z = pad_zip(r["customer_zip_code_prefix"])
        st = r["customer_state"].strip().upper()
        st_name, region = STATE_REGION.get(st, (st, "Autre"))
        rec, freq, mon, rs, fs, ms, seg = uid_rfm.get(uid, (999, 0, 0.0, 1, 1, 1, "Non livre / Annule"))
        dim_customer.append({
            "customer_id": cid,
            "customer_unique_id": uid,
            "zip_code_prefix": z,
            "customer_city": clean_city(r["customer_city"]),
            "customer_state": st,
            "customer_state_name": st_name,
            "customer_macro_region": region,
            "rfm_recency_days": rec,
            "rfm_frequency": freq,
            "rfm_monetary": mon,
            "rfm_r_score": rs,
            "rfm_f_score": fs,
            "rfm_m_score": ms,
            "rfm_segment": seg,
        })

    seg_counts = Counter(c["rfm_segment"] for c in dim_customer)
    # Deduplicated by unique customer for accurate reporting
    unique_seg = {}
    for c in dim_customer:
        unique_seg[c["customer_unique_id"]] = c["rfm_segment"]
    quality["transformations"]["rfm_reference_date"] = ref_date.isoformat()
    quality["transformations"]["rfm_unique_customer_segments"] = dict(Counter(unique_seg.values()))

    # 12. Date dimension (cover min purchase date through 2019-03-31 to include 6-month forecast)
    d_start = dt.date(min_purchase_date.year, min_purchase_date.month, 1) if min_purchase_date else dt.date(2016, 9, 1)
    d_end = dt.date(2019, 3, 31)
    dim_date: list[dict] = []
    cur = d_start
    while cur <= d_end:
        dim_date.append({
            "date_key": cur.isoformat(),
            "year": cur.year,
            "quarter": (cur.month - 1) // 3 + 1,
            "quarter_label": f"T{(cur.month - 1) // 3 + 1} {cur.year}",
            "month": cur.month,
            "month_name_fr": MONTH_NAMES_FR[cur.month],
            "month_short_fr": MONTH_SHORT_FR[cur.month],
            "year_month": cur.strftime("%Y-%m"),
            "year_month_sort": cur.year * 100 + cur.month,
            "day": cur.day,
            "day_of_week": cur.weekday() + 1,
            "day_name_fr": DAY_NAMES_FR[cur.weekday()],
            "is_weekend": 1 if cur.weekday() >= 5 else 0,
            "is_complete_month_olist": 1 if ("2017-01" <= cur.strftime("%Y-%m") <= "2018-08") else 0,
        })
        cur += dt.timedelta(days=1)

    # 13. Write warehouse CSVs (UTF-8 without BOM)
    tables = {
        "Dim_Date": dim_date,
        "Dim_Geography": dim_geography,
        "Dim_Customer": dim_customer,
        "Dim_Product": dim_product,
        "Dim_Seller": dim_seller,
        "Dim_Payment_Type": dim_payment_type,
        "Fact_Orders": fact_orders,
        "Fact_Order_Items": fact_order_items,
        "Fact_Payments": fact_payments,
        "Fact_Reviews": fact_reviews,
    }
    quality["warehouse_tables"] = {}
    for tname, rows in tables.items():
        cols = list(rows[0].keys())
        write_csv(f"{tname}.csv", cols, rows)
        quality["warehouse_tables"][tname] = {"rows": len(rows), "cols": len(cols)}
        print(f"Wrote {tname}.csv ({len(rows):,} rows x {len(cols)} cols)")

    # 14. Build SQLite warehouse
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    cur_sql = conn.cursor()
    cur_sql.executescript(
        """
        CREATE TABLE Dim_Date (
            date_key TEXT PRIMARY KEY,
            year INTEGER, quarter INTEGER, quarter_label TEXT,
            month INTEGER, month_name_fr TEXT, month_short_fr TEXT,
            year_month TEXT, year_month_sort INTEGER,
            day INTEGER, day_of_week INTEGER, day_name_fr TEXT,
            is_weekend INTEGER, is_complete_month_olist INTEGER
        );
        CREATE TABLE Dim_Geography (
            zip_code_prefix TEXT PRIMARY KEY,
            latitude REAL, longitude REAL,
            city TEXT, state TEXT, state_name TEXT, macro_region TEXT
        );
        CREATE TABLE Dim_Customer (
            customer_id TEXT PRIMARY KEY,
            customer_unique_id TEXT, zip_code_prefix TEXT,
            customer_city TEXT, customer_state TEXT, customer_state_name TEXT,
            customer_macro_region TEXT,
            rfm_recency_days INTEGER, rfm_frequency INTEGER, rfm_monetary REAL,
            rfm_r_score INTEGER, rfm_f_score INTEGER, rfm_m_score INTEGER, rfm_segment TEXT
        );
        CREATE TABLE Dim_Product (
            product_id TEXT PRIMARY KEY,
            category_pt TEXT, category_en TEXT, macro_category_fr TEXT,
            product_name_length INTEGER, product_description_length INTEGER,
            product_photos_qty INTEGER, product_weight_g REAL,
            product_length_cm REAL, product_height_cm REAL,
            product_width_cm REAL, product_volume_cm3 REAL
        );
        CREATE TABLE Dim_Seller (
            seller_id TEXT PRIMARY KEY,
            zip_code_prefix TEXT, seller_city TEXT,
            seller_state TEXT, seller_state_name TEXT, seller_macro_region TEXT
        );
        CREATE TABLE Dim_Payment_Type (
            payment_type TEXT PRIMARY KEY,
            payment_label_fr TEXT, payment_label_en TEXT
        );
        CREATE TABLE Fact_Orders (
            order_id TEXT PRIMARY KEY,
            customer_id TEXT, order_status TEXT,
            purchase_date TEXT, purchase_timestamp TEXT,
            approved_date TEXT, carrier_date TEXT,
            delivered_date TEXT, estimated_date TEXT,
            order_year_month TEXT,
            approval_hours REAL, carrier_handoff_days REAL,
            delivery_days REAL, estimated_days REAL, delay_days INTEGER,
            is_delivered INTEGER, is_late INTEGER, delay_bucket TEXT
        );
        CREATE TABLE Fact_Order_Items (
            order_id TEXT, order_item_id INTEGER,
            product_id TEXT, seller_id TEXT, customer_id TEXT,
            purchase_date TEXT, order_status TEXT, shipping_limit_date TEXT,
            price REAL, freight_value REAL, item_total REAL,
            PRIMARY KEY (order_id, order_item_id)
        );
        CREATE TABLE Fact_Payments (
            order_id TEXT, payment_sequential INTEGER,
            customer_id TEXT, purchase_date TEXT, order_status TEXT,
            payment_type TEXT, payment_installments INTEGER, payment_value REAL,
            PRIMARY KEY (order_id, payment_sequential)
        );
        CREATE TABLE Fact_Reviews (
            review_id TEXT, order_id TEXT,
            customer_id TEXT, purchase_date TEXT, order_status TEXT,
            review_score INTEGER, has_comment_title INTEGER,
            has_comment_message INTEGER, comment_length INTEGER,
            review_creation_date TEXT, review_answer_date TEXT, response_days REAL,
            PRIMARY KEY (review_id, order_id)
        );
        """
    )

    for tname, rows in tables.items():
        cols = list(rows[0].keys())
        placeholders = ",".join("?" for _ in cols)
        col_list = ",".join(cols)
        data = [
            tuple(None if row[c] == "" else row[c] for c in cols)
            for row in rows
        ]
        cur_sql.executemany(f"INSERT INTO {tname} ({col_list}) VALUES ({placeholders})", data)

    cur_sql.executescript(
        """
        CREATE INDEX idx_orders_date ON Fact_Orders(purchase_date);
        CREATE INDEX idx_orders_cust ON Fact_Orders(customer_id);
        CREATE INDEX idx_items_date ON Fact_Order_Items(purchase_date);
        CREATE INDEX idx_items_prod ON Fact_Order_Items(product_id);
        CREATE INDEX idx_items_sell ON Fact_Order_Items(seller_id);
        CREATE INDEX idx_items_cust ON Fact_Order_Items(customer_id);
        CREATE INDEX idx_pay_type ON Fact_Payments(payment_type);
        CREATE INDEX idx_pay_date ON Fact_Payments(purchase_date);
        CREATE INDEX idx_rev_order ON Fact_Reviews(order_id);
        CREATE INDEX idx_cust_unique ON Dim_Customer(customer_unique_id);
        """
    )
    conn.commit()
    conn.close()

    # Check zip coverage of customers/sellers against Dim_Geography
    cust_zip_missing = sum(1 for c in dim_customer if c["zip_code_prefix"] not in geo_lookup)
    sell_zip_missing = sum(1 for s in dim_seller if s["zip_code_prefix"] not in geo_lookup)
    quality["anomalies"]["customers_zip_not_in_geolocation"] = cust_zip_missing
    quality["anomalies"]["sellers_zip_not_in_geolocation"] = sell_zip_missing

    report_path = WH_DIR / "data_quality_report.json"
    report_path.write_text(json.dumps(quality, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved SQLite warehouse: {DB_PATH}")
    print(f"Saved data quality report: {report_path}")


if __name__ == "__main__":
    main()
