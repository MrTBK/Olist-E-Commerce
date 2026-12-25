#!/usr/bin/env python3
"""Generate a complete PBIP (TMDL + PBIR) Power BI Project for Olist BI.

Outputs under /home/tbk/Projects/powerbi/powerbi/:
- Olist_BI.pbip
- Olist_BI.SemanticModel/ (definition.pbism v4.2, TMDL model, 11 tables, relationships, measures)
- Olist_BI.Report/ (definition.pbir v4.0, PBIR report.json, custom theme, 5 report pages)
"""

from __future__ import annotations

import json
import pathlib
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
PBI_DIR = ROOT / "powerbi"
SM_DIR = PBI_DIR / "Olist_BI.SemanticModel"
REP_DIR = PBI_DIR / "Olist_BI.Report"

NAMESPACE = uuid.UUID("7f3c8e2a-91d4-4b6a-a0e5-1c2d3e4f5a6b")


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(NAMESPACE, name))


def write_text(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # UTF-8 without BOM per PBIP rules
    path.write_text(content, encoding="utf-8", newline="\n")


def write_json(path: pathlib.Path, obj: dict) -> None:
    write_text(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def m_csv_partition(table_name: str, filename: str, col_types: list[tuple[str, str]]) -> str:
    ncols = len(col_types)
    type_lines = ",\n".join(f'\t\t\t\t        {{"{c}", {t}}}' for c, t in col_types)
    return (
        f"\tpartition {table_name} = m\n"
        f"\t\tmode: import\n"
        f"\t\tsource =\n"
        f"\t\t\t\tlet\n"
        f'\t\t\t\t    Source = Csv.Document(File.Contents(#"Source Folder" & "\\{filename}"), [Delimiter=",", Columns={ncols}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n'
        f"\t\t\t\t    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n"
        f"\t\t\t\t    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {{\n"
        f"{type_lines}\n"
        f'\t\t\t\t    }}, "en-US")\n'
        f"\t\t\t\tin\n"
        f"\t\t\t\t    ChangedTypes\n"
    )


def col_block(
    name: str,
    dtype: str,
    source_col: str | None = None,
    hidden: bool = False,
    is_key: bool = False,
    summarize: str = "none",
    fmt: str | None = None,
    sort_by: str | None = None,
) -> str:
    lines = [f"\tcolumn {name}"]
    lines.append(f"\t\tdataType: {dtype}")
    if hidden:
        lines.append("\t\tisHidden")
    if is_key:
        lines.append("\t\tisKey")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines.append(f"\t\tsummarizeBy: {summarize}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: {sort_by}")
    lines.append(f"\t\tsourceColumn: {source_col or name}")
    return "\n".join(lines) + "\n"


def table_tmdl(
    name: str,
    filename: str,
    cols: list[dict],
    extra_blocks: str = "",
    data_category: str | None = None,
) -> str:
    parts = [f"table {name}", f"\tlineageTag: {det_uuid('table:' + name)}"]
    if data_category:
        parts.append(f"\tdataCategory: {data_category}")
    parts.append("")
    if extra_blocks:
        parts.append(extra_blocks.rstrip())
        parts.append("")
    m_types = []
    for c in cols:
        parts.append(
            col_block(
                c["name"],
                c["dtype"],
                source_col=c.get("src"),
                hidden=c.get("hidden", False),
                is_key=c.get("key", False),
                summarize=c.get("sum", "none"),
                fmt=c.get("fmt"),
                sort_by=c.get("sort_by"),
            )
        )
        m_types.append((c.get("src", c["name"]), c["m_type"]))
    parts.append(m_csv_partition(name, filename, m_types))
    return "\n".join(parts)


MEASURES = [
    ("Total Revenue", "Chiffre d'affaires HT des commandes livrees (BRL)", "Ventes", "#,##0.00", "CALCULATE ( SUM ( 'Fact_Order_Items'[price] ), 'Fact_Order_Items'[order_status] = \"delivered\" )"),
    ("Total Revenue All Status", "Chiffre d'affaires brut tous statuts (BRL)", "Ventes", "#,##0.00", "SUM ( 'Fact_Order_Items'[price] )"),
    ("Total Freight", "Cout total du fret sur commandes livrees (BRL)", "Logistique", "#,##0.00", "CALCULATE ( SUM ( 'Fact_Order_Items'[freight_value] ), 'Fact_Order_Items'[order_status] = \"delivered\" )"),
    ("Gross Order Value", "Valeur brute totale GMV plus fret (BRL)", "Ventes", "#,##0.00", "[Total Revenue] + [Total Freight]"),
    ("Freight Share %", "Part du fret dans la valeur brute totale", "Logistique", "0.00%", "DIVIDE ( [Total Freight], [Gross Order Value], BLANK () )"),
    ("Total Orders", "Nombre de commandes livrees distinctes", "Ventes", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[order_status] = \"delivered\" )"),
    ("Delivered With Date", "Commandes livrees ayant une date de livraison renseignee", "Logistique", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[is_delivered] = 1 )"),
    ("Total Orders All", "Nombre total de commandes tous statuts", "Ventes", "#,##0", "DISTINCTCOUNT ( 'Fact_Orders'[order_id] )"),
    ("Average Order Value", "Panier moyen par commande livree (BRL)", "Ventes", "#,##0.00", "DIVIDE ( [Total Revenue], [Total Orders], BLANK () )"),
    ("Total Items Sold", "Nombre d'articles vendus sur commandes livrees", "Produits", "#,##0", "CALCULATE ( COUNTROWS ( 'Fact_Order_Items' ), 'Fact_Order_Items'[order_status] = \"delivered\" )"),
    ("Avg Items per Order", "Nombre moyen d'articles par commande", "Produits", "0.00", "DIVIDE ( [Total Items Sold], [Total Orders], BLANK () )"),
    ("Canceled Orders", "Nombre de commandes annulees", "Ventes", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[order_status] = \"canceled\" )"),
    ("Cancellation Rate %", "Taux d'annulation sur l'ensemble des commandes", "Ventes", "0.00%", "DIVIDE ( [Canceled Orders], [Total Orders All], BLANK () )"),
    ("Revenue PM", "Chiffre d'affaires du mois precedent", "Temporel", "#,##0.00", "CALCULATE ( [Total Revenue], DATEADD ( 'Dim_Date'[date_key], -1, MONTH ) )"),
    ("Revenue MoM %", "Croissance mensuelle du chiffre d'affaires", "Temporel", "+0.0%;-0.0%;0.0%", "DIVIDE ( [Total Revenue] - [Revenue PM], [Revenue PM], BLANK () )"),
    ("Revenue PY", "Chiffre d'affaires N-1 meme periode", "Temporel", "#,##0.00", "CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Dim_Date'[date_key] ) )"),
    ("Revenue YoY %", "Croissance annuelle du chiffre d'affaires", "Temporel", "+0.0%;-0.0%;0.0%", "DIVIDE ( [Total Revenue] - [Revenue PY], [Revenue PY], BLANK () )"),
    ("Revenue YTD", "Chiffre d'affaires cumule annuel", "Temporel", "#,##0.00", "TOTALYTD ( [Total Revenue], 'Dim_Date'[date_key] )"),
    ("Revenue 3M Moving Avg", "Moyenne mobile 3 mois du chiffre d'affaires", "Temporel", "#,##0.00", "AVERAGEX ( DATESINPERIOD ( 'Dim_Date'[date_key], LASTDATE ( 'Dim_Date'[date_key] ), -3, MONTH ), [Total Revenue] )"),
    ("Unique Customers", "Nombre de clients uniques ayant une commande livree", "Clients", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Dim_Customer'[customer_unique_id] ), CROSSFILTER ( 'Fact_Orders'[customer_id], 'Dim_Customer'[customer_id], BOTH ), 'Fact_Orders'[order_status] = \"delivered\" )"),
    ("Repeat Customers", "Clients uniques ayant passe plus d'une commande livree", "Clients", "#,##0", "SUMX ( VALUES ( 'Dim_Customer'[customer_unique_id] ), VAR _ordCnt = CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), CROSSFILTER ( 'Fact_Orders'[customer_id], 'Dim_Customer'[customer_id], BOTH ), 'Fact_Orders'[order_status] = \"delivered\" ) RETURN IF ( _ordCnt > 1, 1, 0 ) )"),
    ("Repeat Customer Rate %", "Part des clients uniques recurrents", "Clients", "0.00%", "DIVIDE ( [Repeat Customers], [Unique Customers], BLANK () )"),
    ("Revenue per Customer", "Chiffre d'affaires moyen par client unique", "Clients", "#,##0.00", "DIVIDE ( [Total Revenue], [Unique Customers], BLANK () )"),
    ("Avg Delivery Days", "Delai reel moyen de livraison (jours)", "Logistique", "0.00", "CALCULATE ( AVERAGE ( 'Fact_Orders'[delivery_days] ), 'Fact_Orders'[is_delivered] = 1 )"),
    ("Avg Estimated Days", "Delai estime moyen annonce au client (jours)", "Logistique", "0.00", "CALCULATE ( AVERAGE ( 'Fact_Orders'[estimated_days] ), 'Fact_Orders'[is_delivered] = 1 )"),
    ("Delivery Margin Days", "Marge moyenne entre delai estime et delai reel", "Logistique", "+0.0;-0.0;0.0", "[Avg Estimated Days] - [Avg Delivery Days]"),
    ("Late Orders", "Commandes livrees apres la date estimee", "Logistique", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[is_delivered] = 1, 'Fact_Orders'[is_late] = 1 )"),
    ("Late Delivery Rate %", "Taux de commandes livrees en retard", "Logistique", "0.00%", "DIVIDE ( [Late Orders], [Delivered With Date], BLANK () )"),
    ("On-Time Delivery Rate %", "Taux de livraisons respectant la date estimee", "Logistique", "0.00%", "1 - [Late Delivery Rate %]"),
    ("Avg Delay When Late", "Retard moyen des commandes en retard (jours)", "Logistique", "0.0", "CALCULATE ( AVERAGE ( 'Fact_Orders'[delay_days] ), 'Fact_Orders'[is_delivered] = 1, 'Fact_Orders'[delay_days] > 0 )"),
    ("Avg Carrier Handoff Days", "Delai moyen de remise au transporteur (jours)", "Logistique", "0.00", "CALCULATE ( AVERAGE ( 'Fact_Orders'[carrier_handoff_days] ), 'Fact_Orders'[is_delivered] = 1 )"),
    ("Avg Review Score", "Score moyen des avis clients tous statuts (1 a 5)", "Satisfaction", "0.00", "AVERAGE ( 'Fact_Reviews'[review_score] )"),
    ("Avg Review Score Delivered", "Score moyen des avis sur commandes livrees uniquement (1 a 5)", "Satisfaction", "0.00", "CALCULATE ( AVERAGE ( 'Fact_Reviews'[review_score] ), 'Fact_Reviews'[order_status] = \"delivered\" )"),
    ("Review Count", "Nombre d'avis clients dedoublonnes", "Satisfaction", "#,##0", "COUNTROWS ( 'Fact_Reviews' )"),
    ("Positive Reviews %", "Part des avis 4 et 5 etoiles", "Satisfaction", "0.0%", "DIVIDE ( CALCULATE ( COUNTROWS ( 'Fact_Reviews' ), 'Fact_Reviews'[review_score] >= 4 ), [Review Count], BLANK () )"),
    ("Detractor Reviews %", "Part des avis 1 et 2 etoiles", "Satisfaction", "0.0%", "DIVIDE ( CALCULATE ( COUNTROWS ( 'Fact_Reviews' ), 'Fact_Reviews'[review_score] <= 2 ), [Review Count], BLANK () )"),
    ("Active Sellers", "Nombre de vendeurs actifs distincts tous statuts", "Produits", "#,##0", "DISTINCTCOUNT ( 'Fact_Order_Items'[seller_id] )"),
    ("Active Sellers Delivered", "Nombre de vendeurs avec au moins une commande livree", "Produits", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Fact_Order_Items'[seller_id] ), 'Fact_Order_Items'[order_status] = \"delivered\" )"),
    ("Active Products", "Nombre de produits vendus distincts tous statuts", "Produits", "#,##0", "DISTINCTCOUNT ( 'Fact_Order_Items'[product_id] )"),
    ("Total Payments Value", "Montant total des paiements enregistres tous statuts (BRL, hors preuve de reglement)", "Paiements", "#,##0.00", "SUM ( 'Fact_Payments'[payment_value] )"),
    ("Avg Installments", "Nombre moyen de mensualites de paiement", "Paiements", "0.00", "AVERAGE ( 'Fact_Payments'[payment_installments] )"),
    ("Forecast Revenue", "Prevision mensuelle du modele selectionne sur validation (BRL)", "Previsions", "#,##0.00", "CALCULATE ( SUM ( 'Fact_Forecast'[value] ), 'Fact_Forecast'[is_selected] = 1 )"),
    ("Forecast Lower 80%", "Borne basse intervalle approx. 80% (BRL)", "Previsions", "#,##0.00", "CALCULATE ( SUM ( 'Fact_Forecast'[lower_80] ), 'Fact_Forecast'[is_selected] = 1 )"),
    ("Forecast Upper 80%", "Borne haute intervalle approx. 80% (BRL)", "Previsions", "#,##0.00", "CALCULATE ( SUM ( 'Fact_Forecast'[upper_80] ), 'Fact_Forecast'[is_selected] = 1 )"),
    ("MoM Status Color", "Couleur IBCS selon croissance mensuelle", "Couleurs", "", "IF ( [Revenue MoM %] >= 0, \"#44C088\", \"#ED7373\" )"),
    ("Late Rate Color", "Couleur IBCS selon taux de retard SLA", "Couleurs", "", "IF ( [Late Delivery Rate %] <= 0.05, \"#44C088\", IF ( [Late Delivery Rate %] <= 0.08, \"#E09F3E\", \"#ED7373\" ) )"),
    ("Review Score Color", "Couleur IBCS selon note moyenne avis", "Couleurs", "", "IF ( [Avg Review Score] >= 4.0, \"#44C088\", IF ( [Avg Review Score] >= 3.0, \"#E09F3E\", \"#ED7373\" ) )"),
]


def build_measures_table() -> str:
    lines = [
        "table _Measures",
        f"\tlineageTag: {det_uuid('table:_Measures')}",
        "",
    ]
    for m_name, desc, folder, fmt, expr in MEASURES:
        lines.append(f"\t/// {desc}")
        lines.append(f"\tmeasure '{m_name}' =")
        lines.append(f"\t\t\t{expr}")
        lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tdisplayFolder: {folder}")
        lines.append(f"\t\tlineageTag: {det_uuid('measure:' + m_name)}")
        lines.append("")
    lines.extend([
        "\tcolumn _Placeholder",
        "\t\tdataType: int64",
        "\t\tisHidden",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: _Placeholder",
        "",
        "\tpartition _Measures = calculated",
        "\t\tmode: import",
        '\t\tsource = ROW ( "_Placeholder", 1 )',
        "",
    ])
    return "\n".join(lines)


def build_semantic_model() -> None:
    write_json(
        SM_DIR / "definition.pbism",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.2",
            "settings": {},
        },
    )
    write_json(
        SM_DIR / ".platform",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.1.0/schema.json",
            "metadata": {"type": "SemanticModel", "displayName": "Olist_BI"},
            "config": {"version": "2.0", "logicalId": det_uuid("platform:SemanticModel")},
        },
    )

    def_dir = SM_DIR / "definition"
    write_text(def_dir / "database.tmdl", "database Olist_BI\n\tcompatibilityLevel: 1600\n")

    table_names = [
        "Dim_Date",
        "Dim_Geography",
        "Dim_Customer",
        "Dim_Product",
        "Dim_Seller",
        "Dim_Payment_Type",
        "Fact_Orders",
        "Fact_Order_Items",
        "Fact_Payments",
        "Fact_Reviews",
        "Fact_Forecast",
        "_Measures",
    ]
    model_lines = [
        "model Model",
        "\tculture: fr-FR",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tdiscourageImplicitMeasures",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
    ]
    for t in table_names:
        model_lines.append(f"ref table {t}")
    model_lines.append("")
    model_lines.append("ref expression 'Source Folder'")
    model_lines.append("")
    write_text(def_dir / "model.tmdl", "\n".join(model_lines))

    # Parameterized folder path — users update this once in Power Query on Windows
    default_win_path = "C:\\\\olist_powerbi\\\\data\\\\warehouse"
    write_text(
        def_dir / "expressions.tmdl",
        f'expression \'Source Folder\' = "{default_win_path}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {det_uuid('expr:Source Folder')}\n",
    )

    rels = [
        ("Fact_Orders.purchase_date", "Dim_Date.date_key", True),
        ("Fact_Orders.customer_id", "Dim_Customer.customer_id", True),
        ("Dim_Customer.zip_code_prefix", "Dim_Geography.zip_code_prefix", True),
        ("Fact_Order_Items.order_id", "Fact_Orders.order_id", True),
        ("Fact_Order_Items.product_id", "Dim_Product.product_id", True),
        ("Fact_Order_Items.seller_id", "Dim_Seller.seller_id", True),
        ("Fact_Payments.order_id", "Fact_Orders.order_id", True),
        ("Fact_Payments.payment_type", "Dim_Payment_Type.payment_type", True),
        ("Fact_Reviews.order_id", "Fact_Orders.order_id", True),
        ("Fact_Forecast.month_date", "Dim_Date.date_key", True),
    ]
    rel_lines = []
    for frm, to, active in rels:
        rel_lines.append(f"relationship {det_uuid('rel:' + frm + '->' + to)}")
        if not active:
            rel_lines.append("\tisActive: false")
        rel_lines.append(f"\tfromColumn: {frm}")
        rel_lines.append(f"\ttoColumn: {to}")
        rel_lines.append("")
    write_text(def_dir / "relationships.tmdl", "\n".join(rel_lines))

    tables_dir = def_dir / "tables"
    write_text(
        tables_dir / "Dim_Date.tmdl",
        table_tmdl(
            "Dim_Date",
            "Dim_Date.csv",
            [
                {"name": "date_key", "dtype": "dateTime", "m_type": "type date", "key": True, "fmt": "Short Date"},
                {"name": "year", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "quarter", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "quarter_label", "dtype": "string", "m_type": "type text"},
                {"name": "month", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "month_name_fr", "dtype": "string", "m_type": "type text", "sort_by": "month"},
                {"name": "month_short_fr", "dtype": "string", "m_type": "type text", "sort_by": "month"},
                {"name": "year_month", "dtype": "string", "m_type": "type text", "sort_by": "year_month_sort"},
                {"name": "year_month_sort", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "day", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "day_of_week", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "day_name_fr", "dtype": "string", "m_type": "type text", "sort_by": "day_of_week"},
                {"name": "is_weekend", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "is_complete_month_olist", "dtype": "int64", "m_type": "Int64.Type"},
            ],
            data_category="Time",
            extra_blocks=(
                "\thierarchy 'Calendrier'\n\n"
                "\t\tlevel Annee\n\t\t\tcolumn: year\n\n"
                "\t\tlevel Trimestre\n\t\t\tcolumn: quarter_label\n\n"
                "\t\tlevel Mois\n\t\t\tcolumn: year_month"
            ),
        ),
    )
    write_text(
        tables_dir / "Dim_Geography.tmdl",
        table_tmdl(
            "Dim_Geography",
            "Dim_Geography.csv",
            [
                {"name": "zip_code_prefix", "dtype": "string", "m_type": "type text", "key": True},
                {"name": "latitude", "dtype": "double", "m_type": "type number"},
                {"name": "longitude", "dtype": "double", "m_type": "type number"},
                {"name": "city", "dtype": "string", "m_type": "type text"},
                {"name": "state", "dtype": "string", "m_type": "type text"},
                {"name": "state_name", "dtype": "string", "m_type": "type text"},
                {"name": "macro_region", "dtype": "string", "m_type": "type text"},
            ],
        ),
    )
    write_text(
        tables_dir / "Dim_Customer.tmdl",
        table_tmdl(
            "Dim_Customer",
            "Dim_Customer.csv",
            [
                {"name": "customer_id", "dtype": "string", "m_type": "type text", "key": True, "hidden": True},
                {"name": "customer_unique_id", "dtype": "string", "m_type": "type text"},
                {"name": "zip_code_prefix", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "customer_city", "dtype": "string", "m_type": "type text"},
                {"name": "customer_state", "dtype": "string", "m_type": "type text"},
                {"name": "customer_state_name", "dtype": "string", "m_type": "type text"},
                {"name": "customer_macro_region", "dtype": "string", "m_type": "type text"},
                {"name": "rfm_recency_days", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "rfm_frequency", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "rfm_monetary", "dtype": "double", "m_type": "type number"},
                {"name": "rfm_r_score", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "rfm_f_score", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "rfm_m_score", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "rfm_segment", "dtype": "string", "m_type": "type text"},
            ],
        ),
    )
    write_text(
        tables_dir / "Dim_Product.tmdl",
        table_tmdl(
            "Dim_Product",
            "Dim_Product.csv",
            [
                {"name": "product_id", "dtype": "string", "m_type": "type text", "key": True, "hidden": True},
                {"name": "category_pt", "dtype": "string", "m_type": "type text"},
                {"name": "category_en", "dtype": "string", "m_type": "type text"},
                {"name": "macro_category_fr", "dtype": "string", "m_type": "type text"},
                {"name": "product_name_length", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "product_description_length", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "product_photos_qty", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "product_weight_g", "dtype": "double", "m_type": "type number"},
                {"name": "product_length_cm", "dtype": "double", "m_type": "type number"},
                {"name": "product_height_cm", "dtype": "double", "m_type": "type number"},
                {"name": "product_width_cm", "dtype": "double", "m_type": "type number"},
                {"name": "product_volume_cm3", "dtype": "double", "m_type": "type number"},
            ],
            extra_blocks=(
                "\thierarchy 'Categorie Produit'\n\n"
                "\t\tlevel 'Macro Categorie'\n\t\t\tcolumn: macro_category_fr\n\n"
                "\t\tlevel Categorie\n\t\t\tcolumn: category_en"
            ),
        ),
    )
    write_text(
        tables_dir / "Dim_Seller.tmdl",
        table_tmdl(
            "Dim_Seller",
            "Dim_Seller.csv",
            [
                {"name": "seller_id", "dtype": "string", "m_type": "type text", "key": True},
                {"name": "zip_code_prefix", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "seller_city", "dtype": "string", "m_type": "type text"},
                {"name": "seller_state", "dtype": "string", "m_type": "type text"},
                {"name": "seller_state_name", "dtype": "string", "m_type": "type text"},
                {"name": "seller_macro_region", "dtype": "string", "m_type": "type text"},
            ],
        ),
    )
    write_text(
        tables_dir / "Dim_Payment_Type.tmdl",
        table_tmdl(
            "Dim_Payment_Type",
            "Dim_Payment_Type.csv",
            [
                {"name": "payment_type", "dtype": "string", "m_type": "type text", "key": True, "hidden": True},
                {"name": "payment_label_fr", "dtype": "string", "m_type": "type text"},
                {"name": "payment_label_en", "dtype": "string", "m_type": "type text"},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Orders.tmdl",
        table_tmdl(
            "Fact_Orders",
            "Fact_Orders.csv",
            [
                {"name": "order_id", "dtype": "string", "m_type": "type text", "key": True},
                {"name": "customer_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "order_status", "dtype": "string", "m_type": "type text"},
                {"name": "purchase_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "purchase_timestamp", "dtype": "dateTime", "m_type": "type datetime", "hidden": True},
                {"name": "approved_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "carrier_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "delivered_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "estimated_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "order_year_month", "dtype": "string", "m_type": "type text"},
                {"name": "approval_hours", "dtype": "double", "m_type": "type number"},
                {"name": "carrier_handoff_days", "dtype": "double", "m_type": "type number"},
                {"name": "delivery_days", "dtype": "double", "m_type": "type number"},
                {"name": "estimated_days", "dtype": "double", "m_type": "type number"},
                {"name": "delay_days", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "is_delivered", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "is_late", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "delay_bucket", "dtype": "string", "m_type": "type text"},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Order_Items.tmdl",
        table_tmdl(
            "Fact_Order_Items",
            "Fact_Order_Items.csv",
            [
                {"name": "order_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "order_item_id", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "product_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "seller_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "customer_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "purchase_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "order_status", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "shipping_limit_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "price", "dtype": "double", "m_type": "type number"},
                {"name": "freight_value", "dtype": "double", "m_type": "type number"},
                {"name": "item_total", "dtype": "double", "m_type": "type number"},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Payments.tmdl",
        table_tmdl(
            "Fact_Payments",
            "Fact_Payments.csv",
            [
                {"name": "order_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "payment_sequential", "dtype": "int64", "m_type": "Int64.Type", "hidden": True},
                {"name": "customer_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "purchase_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "order_status", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "payment_type", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "payment_installments", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "payment_value", "dtype": "double", "m_type": "type number"},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Reviews.tmdl",
        table_tmdl(
            "Fact_Reviews",
            "Fact_Reviews.csv",
            [
                {"name": "review_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "order_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "customer_id", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "purchase_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "order_status", "dtype": "string", "m_type": "type text", "hidden": True},
                {"name": "review_score", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "has_comment_title", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "has_comment_message", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "comment_length", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "review_creation_date", "dtype": "dateTime", "m_type": "type date"},
                {"name": "review_answer_date", "dtype": "dateTime", "m_type": "type date"},
                {"name": "response_days", "dtype": "double", "m_type": "type number"},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Forecast.tmdl",
        table_tmdl(
            "Fact_Forecast",
            "Fact_Forecast.csv",
            [
                {"name": "month_date", "dtype": "dateTime", "m_type": "type date", "hidden": True},
                {"name": "year_month", "dtype": "string", "m_type": "type text"},
                {"name": "model_name", "dtype": "string", "m_type": "type text"},
                {"name": "series_type", "dtype": "string", "m_type": "type text"},
                {"name": "value", "dtype": "double", "m_type": "type number"},
                {"name": "lower_80", "dtype": "double", "m_type": "type number"},
                {"name": "upper_80", "dtype": "double", "m_type": "type number"},
                {"name": "lower_95", "dtype": "double", "m_type": "type number"},
                {"name": "upper_95", "dtype": "double", "m_type": "type number"},
                {"name": "wape_val", "dtype": "double", "m_type": "type number"},
                {"name": "wape_test", "dtype": "double", "m_type": "type number"},
                {"name": "mape_test", "dtype": "double", "m_type": "type number"},
                {"name": "is_selected", "dtype": "int64", "m_type": "Int64.Type"},
                {"name": "ensemble_weight", "dtype": "double", "m_type": "type number"},
            ],
        ),
    )
    write_text(tables_dir / "_Measures.tmdl", build_measures_table())


def field_col(entity: str, prop: str) -> dict:
    return {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def field_msr(prop: str, entity: str = "_Measures") -> dict:
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


VISUAL_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.13.0/schema.json"


def vis_container(
    name: str,
    x: int,
    y: int,
    z: int,
    w: int,
    h: int,
    tab: int,
    vtype: str,
    query_state: dict,
    title: str | None = None,
    objects: dict | None = None,
) -> dict:
    visual_obj: dict = {
        "visualType": vtype,
        "query": {"queryState": query_state},
        "drillFilterOtherVisuals": True,
    }
    if objects:
        visual_obj["objects"] = objects
    if title:
        visual_obj["visualContainerObjects"] = {
            "title": [
                {
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                    }
                }
            ]
        }
    return {
        "$schema": VISUAL_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": tab},
        "visual": visual_obj,
    }


def kpi_card(
    name: str,
    x: int,
    y: int,
    z: int,
    tab: int,
    measure_name: str,
    label: str,
    w: int = 230,
    h: int = 104,
    color_measure: str | None = None,
) -> dict:
    objs = None
    if color_measure:
        objs = {
            "labels": [
                {
                    "properties": {
                        "color": {
                            "solid": {
                                "color": {
                                    "expr": {
                                        "Measure": {
                                            "Expression": {"SourceRef": {"Entity": "_Measures"}},
                                            "Property": color_measure,
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            ]
        }
    return vis_container(
        name, x, y, z, w, h, tab, "card",
        {"Values": {"projections": [field_msr(measure_name)]}},
        title=label,
        objects=objs,
    )


def build_report() -> None:
    write_json(
        REP_DIR / "definition.pbir",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../Olist_BI.SemanticModel"}},
        },
    )
    write_json(
        REP_DIR / ".platform",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.1.0/schema.json",
            "metadata": {"type": "Report", "displayName": "Olist_BI"},
            "config": {"version": "2.0", "logicalId": det_uuid("platform:Report")},
        },
    )

    # Theme based on pbi-report-design + IBCS status palette (shared styling, no clutter)
    theme_path = REP_DIR / "StaticResources" / "RegisteredResources" / "OlistTheme.json"
    write_json(
        theme_path,
        {
            "name": "Olist Executive IBCS",
            "dataColors": ["#0F2942", "#0E7C7B", "#D95D39", "#E09F3E", "#3B82A6", "#44C088", "#64748B", "#B56576"],
            "background": "#F8FAFC",
            "foreground": "#0F172A",
            "tableAccent": "#0E7C7B",
            "good": "#44C088",
            "neutral": "#E09F3E",
            "bad": "#ED7373",
            "maximum": "#0E7C7B",
            "center": "#E2E8F0",
            "minimum": "#D95D39",
            "textClasses": {
                "title": {"fontFace": "Segoe UI Semibold", "fontSize": 11, "color": "#0F2942"},
                "header": {"fontFace": "Segoe UI Semibold", "fontSize": 10, "color": "#0F172A"},
                "label": {"fontFace": "Segoe UI", "fontSize": 9, "color": "#475569"},
                "callout": {"fontFace": "Segoe UI Bold", "fontSize": 24, "color": "#0F2942"},
            },
            "visualStyles": {
                "*": {
                    "*": {
                        "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                        "border": [{"show": True, "color": {"solid": {"color": "#CBD5E1"}}, "radius": 8, "width": 1}],
                        "dropShadow": [{"show": False}],
                        "title": [{"show": True, "fontColor": {"solid": {"color": "#0F2942"}}, "fontSize": 11, "fontFamily": "Segoe UI Semibold", "alignment": "left"}],
                    }
                },
                "card": {
                    "*": {
                        "categoryLabels": [{"show": False}],
                        "labels": [{"fontSize": 22, "fontFamily": "Segoe UI Bold", "color": {"solid": {"color": "#0F2942"}}}],
                    }
                },
                "slicer": {
                    "*": {
                        "header": [{"show": True, "fontColor": {"solid": {"color": "#0F2942"}}, "textSize": 9}],
                        "items": [{"fontColor": {"solid": {"color": "#1E293B"}}, "textSize": 9}],
                    }
                },
                "clusteredBarChart": {
                    "*": {
                        "categoryAxis": [{"showAxisTitle": False, "fontSize": 9, "labelColor": {"solid": {"color": "#334155"}}}],
                        "valueAxis": [{"showAxisTitle": False, "gridlineShow": True, "gridlineColor": {"solid": {"color": "#E2E8F0"}}}],
                        "labels": [{"show": True, "fontSize": 8, "color": {"solid": {"color": "#0F2942"}}}],
                    }
                },
                "clusteredColumnChart": {
                    "*": {
                        "categoryAxis": [{"showAxisTitle": False, "fontSize": 9, "labelColor": {"solid": {"color": "#334155"}}}],
                        "valueAxis": [{"showAxisTitle": False, "gridlineShow": True, "gridlineColor": {"solid": {"color": "#E2E8F0"}}}],
                        "labels": [{"show": True, "fontSize": 8, "color": {"solid": {"color": "#0F2942"}}}],
                    }
                },
                "lineChart": {
                    "*": {
                        "categoryAxis": [{"showAxisTitle": False, "fontSize": 9}],
                        "valueAxis": [{"showAxisTitle": False, "gridlineShow": True, "gridlineColor": {"solid": {"color": "#E2E8F0"}}}],
                        "legend": [{"show": True, "position": "Top"}],
                    }
                },
                "lineClusteredColumnComboChart": {
                    "*": {
                        "categoryAxis": [{"showAxisTitle": False, "fontSize": 9}],
                        "valueAxis": [{"showAxisTitle": False, "gridlineShow": True, "gridlineColor": {"solid": {"color": "#E2E8F0"}}}],
                        "legend": [{"show": True, "position": "Top"}],
                    }
                },
                "donutChart": {
                    "*": {
                        "legend": [{"show": True, "position": "Right"}],
                        "labels": [{"show": True, "labelStyle": "Data value, percent of total"}],
                    }
                },
                "tableEx": {
                    "*": {
                        "grid": [{"gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": "#E2E8F0"}}, "rowPadding": 4}],
                        "columnHeaders": [{"fontColor": {"solid": {"color": "#FFFFFF"}}, "backColor": {"solid": {"color": "#0F2942"}}, "fontSize": 9}],
                    }
                },
            },
        },
    )

    def_dir = REP_DIR / "definition"
    write_json(
        def_dir / "version.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )
    write_json(
        def_dir / "report.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json",
            "themeCollection": {
                "customTheme": {
                    "name": "OlistTheme.json",
                    "type": "RegisteredResources",
                    "version": {"visual": "1.8.0", "report": "2.0.0", "page": "1.3.0"},
                }
            },
            "resourcePackages": [
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [{"name": "OlistTheme.json", "path": "OlistTheme.json", "type": "CustomTheme"}],
                }
            ],
        },
    )

    pages_spec = [
        (
            "pg01Executive",
            "Vue Executive",
            [
                vis_container("v01SlicerYear", 24, 16, 500, 180, 56, 0, "slicer", {"Values": {"projections": [field_col("Dim_Date", "year")]}}, title="Annee"),
                vis_container("v02SlicerRegion", 216, 16, 501, 220, 56, 1, "slicer", {"Values": {"projections": [field_col("Dim_Customer", "customer_macro_region")]}}, title="Region"),
                kpi_card("v03KpiRevenue", 24, 86, 1000, 2, "Total Revenue", "CA livre (BRL)", 236, 104),
                kpi_card("v04KpiOrders", 272, 86, 1001, 3, "Total Orders", "Commandes livrees", 236, 104),
                kpi_card("v05KpiCustomers", 520, 86, 1002, 4, "Unique Customers", "Clients uniques", 236, 104),
                kpi_card("v06KpiAov", 768, 86, 1003, 5, "Average Order Value", "Panier moyen (BRL)", 236, 104),
                kpi_card("v07KpiReview", 1016, 86, 1004, 6, "Avg Review Score", "Note moyenne / 5", 240, 104, color_measure="Review Score Color"),
                vis_container(
                    "v08LineMonthlyGmv", 24, 206, 2000, 748, 244, 7, "lineClusteredColumnComboChart",
                    {
                        "Category": {"projections": [field_col("Dim_Date", "year_month")]},
                        "ColumnY": {"projections": [field_msr("Total Revenue")]},
                        "LineY": {"projections": [field_msr("Revenue 3M Moving Avg")]},
                    },
                    title="CA mensuel livre et moyenne mobile 3 mois",
                ),
                vis_container(
                    "v09DonutPayments", 788, 206, 2001, 468, 244, 8, "donutChart",
                    {
                        "Category": {"projections": [field_col("Dim_Payment_Type", "payment_label_fr")]},
                        "Y": {"projections": [field_msr("Total Payments Value")]},
                    },
                    title="Repartition des paiements par mode",
                ),
                vis_container(
                    "v10BarMacroCat", 24, 464, 2002, 608, 236, 9, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Product", "macro_category_fr")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="CA livre par macro-categorie",
                ),
                vis_container(
                    "v11BarStates", 648, 464, 2003, 608, 236, 10, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Customer", "customer_state")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="CA livre par Etat bresilien",
                ),
            ],
        ),
        (
            "pg02Customers",
            "Clients et RFM",
            [
                vis_container("v01SlicerSeg", 24, 16, 500, 260, 56, 0, "slicer", {"Values": {"projections": [field_col("Dim_Customer", "rfm_segment")]}}, title="Segment RFM"),
                kpi_card("v02KpiUniq", 24, 86, 1000, 1, "Unique Customers", "Clients uniques livres", 296, 104),
                kpi_card("v03KpiRepeat", 336, 86, 1001, 2, "Repeat Customer Rate %", "Taux de re-achat", 296, 104),
                kpi_card("v04KpiRevCust", 648, 86, 1002, 3, "Revenue per Customer", "CA par client (BRL)", 296, 104),
                kpi_card("v05KpiPosRev", 960, 86, 1003, 4, "Positive Reviews %", "Part avis 4-5 etoiles", 296, 104),
                vis_container(
                    "v06BarRfmSeg", 24, 206, 2000, 608, 244, 5, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Customer", "rfm_segment")]},
                        "Y": {"projections": [field_msr("Unique Customers")]},
                    },
                    title="Clients uniques par segment RFM",
                ),
                vis_container(
                    "v07ColRevBySeg", 648, 206, 2001, 608, 244, 6, "clusteredColumnChart",
                    {
                        "Category": {"projections": [field_col("Dim_Customer", "rfm_segment")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="CA livre par segment RFM",
                ),
                vis_container(
                    "v08TableStateCust", 24, 464, 2002, 1232, 236, 7, "tableEx",
                    {
                        "Values": {
                            "projections": [
                                field_col("Dim_Customer", "customer_state_name"),
                                field_col("Dim_Customer", "customer_macro_region"),
                                field_msr("Unique Customers"),
                                field_msr("Total Revenue"),
                                field_msr("Revenue per Customer"),
                                field_msr("Avg Review Score"),
                            ]
                        }
                    },
                    title="Detail clientele par Etat",
                ),
            ],
        ),
        (
            "pg03ProductsSellers",
            "Produits et Vendeurs",
            [
                vis_container("v01SlicerCat", 24, 16, 500, 260, 56, 0, "slicer", {"Values": {"projections": [field_col("Dim_Product", "macro_category_fr")]}}, title="Macro-categorie"),
                kpi_card("v02KpiProd", 24, 86, 1000, 1, "Active Products", "Produits vendus", 296, 104),
                kpi_card("v03KpiSell", 336, 86, 1001, 2, "Active Sellers", "Vendeurs actifs", 296, 104),
                kpi_card("v04KpiItems", 648, 86, 1002, 3, "Total Items Sold", "Articles livres", 296, 104),
                kpi_card("v05KpiFreightPct", 960, 86, 1003, 4, "Freight Share %", "Part du fret (%)", 296, 104),
                vis_container(
                    "v06BarTopCat", 24, 206, 2000, 608, 244, 5, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Product", "category_en")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="Top categories par CA livre",
                ),
                vis_container(
                    "v07BarSellerReg", 648, 206, 2001, 608, 244, 6, "clusteredColumnChart",
                    {
                        "Category": {"projections": [field_col("Dim_Seller", "seller_state")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="CA genere par Etat vendeur",
                ),
                vis_container(
                    "v08TableTopSellers", 24, 464, 2002, 1232, 236, 7, "tableEx",
                    {
                        "Values": {
                            "projections": [
                                field_col("Dim_Seller", "seller_id"),
                                field_col("Dim_Seller", "seller_city"),
                                field_col("Dim_Seller", "seller_state"),
                                field_msr("Total Revenue"),
                                field_msr("Total Items Sold"),
                                field_msr("Total Freight"),
                                field_msr("Avg Review Score"),
                            ]
                        }
                    },
                    title="Classement des vendeurs",
                ),
            ],
        ),
        (
            "pg04Logistics",
            "Logistique et Delais",
            [
                vis_container("v01SlicerRegion", 24, 16, 500, 240, 56, 0, "slicer", {"Values": {"projections": [field_col("Dim_Customer", "customer_macro_region")]}}, title="Region"),
                kpi_card("v02KpiDeliv", 24, 86, 1000, 1, "Avg Delivery Days", "Delai reel moyen (j)", 236, 104),
                kpi_card("v03KpiEst", 272, 86, 1001, 2, "Avg Estimated Days", "Delai estime (j)", 236, 104),
                kpi_card("v04KpiLateRate", 520, 86, 1002, 3, "Late Delivery Rate %", "Taux de retard", 236, 104, color_measure="Late Rate Color"),
                kpi_card("v05KpiDelayLate", 768, 86, 1003, 4, "Avg Delay When Late", "Retard moyen (j)", 236, 104),
                kpi_card("v06KpiDetract", 1016, 86, 1004, 5, "Detractor Reviews %", "Avis 1-2 etoiles", 240, 104),
                vis_container(
                    "v07LineLateTrend", 24, 206, 2000, 608, 244, 6, "lineChart",
                    {
                        "Category": {"projections": [field_col("Dim_Date", "year_month")]},
                        "Y": {"projections": [field_msr("Late Delivery Rate %")]},
                    },
                    title="Evolution mensuelle du taux de retard",
                ),
                vis_container(
                    "v08ComboDelayReview", 648, 206, 2001, 608, 244, 7, "lineClusteredColumnComboChart",
                    {
                        "Category": {"projections": [field_col("Fact_Orders", "delay_bucket")]},
                        "ColumnY": {"projections": [field_msr("Total Orders")]},
                        "LineY": {"projections": [field_msr("Avg Review Score")]},
                    },
                    title="Impact des retards sur la note moyenne",
                ),
                vis_container(
                    "v09TableStateLog", 24, 464, 2002, 1232, 236, 8, "tableEx",
                    {
                        "Values": {
                            "projections": [
                                field_col("Dim_Customer", "customer_state_name"),
                                field_col("Dim_Customer", "customer_macro_region"),
                                field_msr("Total Orders"),
                                field_msr("Avg Delivery Days"),
                                field_msr("Late Delivery Rate %"),
                                field_msr("Freight Share %"),
                                field_msr("Avg Review Score"),
                            ]
                        }
                    },
                    title="Performance logistique par Etat",
                ),
            ],
        ),
        (
            "pg05Forecast",
            "Previsions 6 Mois",
            [
                kpi_card("v01KpiForecast", 24, 24, 1000, 0, "Forecast Revenue", "Prevision cumulee 6 mois", 394, 104),
                kpi_card("v02KpiLow80", 434, 24, 1001, 1, "Forecast Lower 80%", "Borne basse IC 80 %", 394, 104),
                kpi_card("v03KpiHigh80", 844, 24, 1002, 2, "Forecast Upper 80%", "Borne haute IC 80 %", 412, 104),
                vis_container(
                    "v04LineForecast", 24, 148, 2000, 1232, 340, 3, "lineChart",
                    {
                        "Category": {"projections": [field_col("Fact_Forecast", "year_month")]},
                        "Series": {"projections": [field_col("Fact_Forecast", "model_name")]},
                        "Y": {"projections": [{"field": {"Column": {"Expression": {"SourceRef": {"Entity": "Fact_Forecast"}}, "Property": "value"}}, "queryRef": "Fact_Forecast.value", "nativeQueryRef": "value"}]},
                    },
                    title="Historique reel et previsions par modele",
                ),
                vis_container(
                    "v05TableForecast", 24, 504, 2001, 1232, 196, 4, "tableEx",
                    {
                        "Values": {
                            "projections": [
                                field_col("Fact_Forecast", "year_month"),
                                field_col("Fact_Forecast", "model_name"),
                                field_col("Fact_Forecast", "series_type"),
                                field_col("Fact_Forecast", "value"),
                                field_col("Fact_Forecast", "wape_val"),
                                field_col("Fact_Forecast", "wape_test"),
                                field_col("Fact_Forecast", "mape_test"),
                                field_col("Fact_Forecast", "ensemble_weight"),
                            ]
                        }
                    },
                    title="Detail des previsions et erreurs validation / test",
                ),
            ],
        ),
    ]

    pages_dir = def_dir / "pages"
    write_json(
        pages_dir / "pages.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
            "pageOrder": [p[0] for p in pages_spec],
            "activePageName": pages_spec[0][0],
        },
    )
    for page_slug, display_name, visuals in pages_spec:
        pdir = pages_dir / page_slug
        write_json(
            pdir / "page.json",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
                "name": page_slug,
                "displayName": display_name,
                "displayOption": "FitToPage",
                "width": 1280,
                "height": 720,
            },
        )
        for v in visuals:
            write_json(pdir / "visuals" / v["name"] / "visual.json", v)


def main() -> None:
    write_json(
        PBI_DIR / "Olist_BI.pbip",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "Olist_BI.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    build_semantic_model()
    build_report()
    print(f"Generated PBIP project at {PBI_DIR / 'Olist_BI.pbip'}")


if __name__ == "__main__":
    main()
