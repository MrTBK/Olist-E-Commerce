#!/usr/bin/env python3
"""Generate the simplified Olist Power BI project (PBIP: TMDL + PBIR).

Matches CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx directly:
- Power Query M reads and cleans directly from data/raw/*.csv
- 5 dimensions + 4 fact tables (fact constellation, 8 active 1:* relationships)
- 18 core DAX measures matching the report KPI table
- 4 report pages with titles, slicers, and simple colors
"""

from __future__ import annotations

import json
import pathlib
import shutil
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
PBI_DIR = ROOT / "powerbi"
SM_DIR = PBI_DIR / "Olist_BI.SemanticModel"
REP_DIR = PBI_DIR / "Olist_BI.Report"
PQ_DIR = PBI_DIR / "power_query"
DAX_DIR = PBI_DIR / "dax"

NAMESPACE = uuid.UUID("7f3c8e2a-91d4-4b6a-a0e5-1c2d3e4f5a6b")
VISUAL_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.13.0/schema.json"


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(NAMESPACE, name))


def write_text(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def write_json(path: pathlib.Path, obj: dict) -> None:
    write_text(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def macro_region_m(state_col: str) -> str:
    return (
        f"if List.Contains({{\"AC\",\"AM\",\"AP\",\"PA\",\"RO\",\"RR\",\"TO\"}}, [{state_col}]) then \"Nord\" "
        f"else if List.Contains({{\"AL\",\"BA\",\"CE\",\"MA\",\"PB\",\"PE\",\"PI\",\"RN\",\"SE\"}}, [{state_col}]) then \"Nord-Est\" "
        f"else if List.Contains({{\"DF\",\"GO\",\"MS\",\"MT\"}}, [{state_col}]) then \"Centre-Ouest\" "
        f"else if List.Contains({{\"ES\",\"MG\",\"RJ\",\"SP\"}}, [{state_col}]) then \"Sud-Est\" "
        f"else if List.Contains({{\"PR\",\"RS\",\"SC\"}}, [{state_col}]) then \"Sud\" "
        f"else \"Autre\""
    )


POWER_QUERIES: dict[str, str] = {
    "Dim_Date": """let
    StartDate = #date(2016, 9, 1),
    EndDate = #date(2018, 10, 31),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    ToTable = Table.FromList(DateList, Splitter.SplitByNothing(), {"date_key"}),
    TypedDate = Table.TransformColumnTypes(ToTable, {{"date_key", type date}}),
    AddYear = Table.AddColumn(TypedDate, "year", each Date.Year([date_key]), Int64.Type),
    AddQuarter = Table.AddColumn(AddYear, "quarter", each "T" & Text.From(Date.QuarterOfYear([date_key])), type text),
    AddMonth = Table.AddColumn(AddQuarter, "month", each Date.Month([date_key]), Int64.Type),
    AddMonthName = Table.AddColumn(AddMonth, "month_name", each Date.MonthName([date_key], "fr-FR"), type text),
    AddYearMonth = Table.AddColumn(AddMonthName, "year_month", each Date.ToText([date_key], "yyyy-MM"), type text),
    AddYearMonthSort = Table.AddColumn(AddYearMonth, "year_month_sort", each Date.Year([date_key]) * 100 + Date.Month([date_key]), Int64.Type),
    AddDayOfWeek = Table.AddColumn(AddYearMonthSort, "day_of_week", each Date.DayOfWeek([date_key], Day.Monday) + 1, Int64.Type),
    AddIsWeekend = Table.AddColumn(AddDayOfWeek, "is_weekend", each if Date.DayOfWeek([date_key], Day.Monday) >= 5 then 1 else 0, Int64.Type),
    AddCompleteMonth = Table.AddColumn(AddIsWeekend, "is_complete_month", each if [date_key] >= #date(2017, 1, 1) and [date_key] <= #date(2018, 8, 31) then 1 else 0, Int64.Type)
in
    AddCompleteMonth""",

    "Dim_Customer": f"""let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\\olist_customers_dataset.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    RenamedCols = Table.RenameColumns(PromotedHeaders, {{
        {{"customer_zip_code_prefix", "zip_code_prefix"}}
    }}),
    TypedCols = Table.TransformColumnTypes(RenamedCols, {{
        {{"customer_id", type text}},
        {{"customer_unique_id", type text}},
        {{"zip_code_prefix", type text}},
        {{"customer_city", type text}},
        {{"customer_state", type text}}
    }}, "en-US"),
    PaddedZip = Table.TransformColumns(TypedCols, {{
        {{"zip_code_prefix", each Text.PadStart(Text.Trim(_), 5, "0"), type text}},
        {{"customer_city", each Text.Proper(Text.Trim(_)), type text}},
        {{"customer_state", each Text.Upper(Text.Trim(_)), type text}}
    }}),
    AddRegion = Table.AddColumn(PaddedZip, "macro_region", each {macro_region_m("customer_state")}, type text),
    Deduplicated = Table.Distinct(AddRegion, {{"customer_id"}})
in
    Deduplicated""",

    "Dim_Seller": f"""let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\\olist_sellers_dataset.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    RenamedCols = Table.RenameColumns(PromotedHeaders, {{
        {{"seller_zip_code_prefix", "zip_code_prefix"}}
    }}),
    TypedCols = Table.TransformColumnTypes(RenamedCols, {{
        {{"seller_id", type text}},
        {{"zip_code_prefix", type text}},
        {{"seller_city", type text}},
        {{"seller_state", type text}}
    }}, "en-US"),
    Standardized = Table.TransformColumns(TypedCols, {{
        {{"zip_code_prefix", each Text.PadStart(Text.Trim(_), 5, "0"), type text}},
        {{"seller_city", each Text.Proper(Text.Trim(_)), type text}},
        {{"seller_state", each Text.Upper(Text.Trim(_)), type text}}
    }}),
    AddRegion = Table.AddColumn(Standardized, "macro_region", each {macro_region_m("seller_state")}, type text),
    Deduplicated = Table.Distinct(AddRegion, {{"seller_id"}})
in
    Deduplicated""",

    "Dim_Product": """let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\\olist_products_dataset.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    RenamedTypos = Table.RenameColumns(PromotedHeaders, {
        {"product_name_lenght", "product_name_length"},
        {"product_description_lenght", "product_description_length"}
    }),
    ReplacedEmptyCat = Table.ReplaceValue(RenamedTypos, "", "unknown", Replacer.ReplaceValue, {"product_category_name"}),
    TypedCols = Table.TransformColumnTypes(ReplacedEmptyCat, {
        {"product_id", type text},
        {"product_category_name", type text},
        {"product_name_length", Int64.Type},
        {"product_description_length", Int64.Type},
        {"product_photos_qty", Int64.Type},
        {"product_weight_g", type number},
        {"product_length_cm", type number},
        {"product_height_cm", type number},
        {"product_width_cm", type number}
    }, "en-US"),
    ReplacedNulls = Table.ReplaceValue(TypedCols, null, "unknown", Replacer.ReplaceValue, {"product_category_name"}),
    ReplacedNullNums = Table.ReplaceValue(ReplacedNulls, null, 0, Replacer.ReplaceValue, {
        "product_name_length", "product_description_length", "product_photos_qty",
        "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"
    }),
    TransSource = Csv.Document(File.Contents(#"Source Folder" & "\\product_category_name_translation.csv"), [Delimiter=",", Columns=2, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    TransPromoted = Table.PromoteHeaders(TransSource, [PromoteAllScalars=true]),
    FirstColName = Table.ColumnNames(TransPromoted){0},
    TransClean = Table.RenameColumns(TransPromoted, {{FirstColName, "product_category_name"}}),
    Merged = Table.NestedJoin(ReplacedNullNums, {"product_category_name"}, TransClean, {"product_category_name"}, "Trans", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Merged, "Trans", {"product_category_name_english"}, {"category_en_raw"}),
    AddCategoryEn = Table.AddColumn(Expanded, "category_en", each
        if [category_en_raw] <> null and [category_en_raw] <> "" then [category_en_raw]
        else if [product_category_name] = "pc_gamer" then "pc_gamer"
        else if [product_category_name] = "portateis_cozinha_e_preparadores_de_alimentos" then "small_kitchen_appliances"
        else if [product_category_name] = "unknown" then "unknown"
        else [product_category_name], type text),
    AddVolume = Table.AddColumn(AddCategoryEn, "product_volume_cm3", each [product_length_cm] * [product_height_cm] * [product_width_cm], type number),
    RenamedCat = Table.RenameColumns(AddVolume, {{"product_category_name", "category_pt"}}),
    RemovedUnused = Table.RemoveColumns(RenamedCat, {"category_en_raw", "product_name_length", "product_description_length"}),
    Deduplicated = Table.Distinct(RemovedUnused, {"product_id"})
in
    Deduplicated""",

    "Dim_Payment_Type": """let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\\olist_order_payments_dataset.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    SelectedCol = Table.SelectColumns(PromotedHeaders, {"payment_type"}),
    TypedCol = Table.TransformColumnTypes(SelectedCol, {{"payment_type", type text}}, "en-US"),
    Deduplicated = Table.Distinct(TypedCol, {"payment_type"}),
    AddLabel = Table.AddColumn(Deduplicated, "payment_label_fr", each
        if [payment_type] = "credit_card" then "Carte de credit"
        else if [payment_type] = "boleto" then "Boleto bancaire"
        else if [payment_type] = "voucher" then "Bon d'achat"
        else if [payment_type] = "debit_card" then "Carte de debit"
        else "Non defini", type text)
in
    AddLabel""",

    "Fact_Orders": """let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\\olist_orders_dataset.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedCols = Table.TransformColumnTypes(PromotedHeaders, {
        {"order_id", type text},
        {"customer_id", type text},
        {"order_status", type text},
        {"order_purchase_timestamp", type datetime},
        {"order_approved_at", type datetime},
        {"order_delivered_carrier_date", type datetime},
        {"order_delivered_customer_date", type datetime},
        {"order_estimated_delivery_date", type datetime}
    }, "en-US"),
    Deduplicated = Table.Distinct(TypedCols, {"order_id"}),
    AddPurchaseDate = Table.AddColumn(Deduplicated, "purchase_date", each Date.From([order_purchase_timestamp]), type date),
    AddDeliveredDate = Table.AddColumn(AddPurchaseDate, "delivered_date", each if [order_delivered_customer_date] <> null then Date.From([order_delivered_customer_date]) else null, type date),
    AddEstimatedDate = Table.AddColumn(AddDeliveredDate, "estimated_date", each if [order_estimated_delivery_date] <> null then Date.From([order_estimated_delivery_date]) else null, type date),
    AddDeliveredFlag = Table.AddColumn(AddEstimatedDate, "is_delivered_with_date", each if [order_status] = "delivered" and [delivered_date] <> null then 1 else 0, Int64.Type),
    AddDeliveryDays = Table.AddColumn(AddDeliveredFlag, "delivery_days", each if [is_delivered_with_date] = 1 and [order_delivered_customer_date] >= [order_purchase_timestamp] then Number.Round(Duration.TotalDays([order_delivered_customer_date] - [order_purchase_timestamp]), 2) else null, type number),
    AddEstimatedDays = Table.AddColumn(AddDeliveryDays, "estimated_days", each if [estimated_date] <> null then Number.Round(Duration.TotalDays([order_estimated_delivery_date] - [order_purchase_timestamp]), 2) else null, type number),
    AddDelayDays = Table.AddColumn(AddEstimatedDays, "delay_days", each if [is_delivered_with_date] = 1 then Duration.Days([delivered_date] - [estimated_date]) else null, Int64.Type),
    AddIsLate = Table.AddColumn(AddDelayDays, "is_late", each if [is_delivered_with_date] = 1 and [delay_days] > 0 then 1 else 0, Int64.Type),
    AddDelayBucket = Table.AddColumn(AddIsLate, "delay_bucket", each
        if [is_delivered_with_date] = 0 then "Non livre"
        else if [delay_days] < -3 then "En avance (>3 j)"
        else if [delay_days] <= 0 then "A l'heure"
        else if [delay_days] <= 3 then "Retard 1-3 j"
        else if [delay_days] <= 7 then "Retard 4-7 j"
        else if [delay_days] <= 14 then "Retard 8-14 j"
        else "Retard >14 j", type text),
    AddDelaySort = Table.AddColumn(AddDelayBucket, "delay_bucket_sort", each
        if [delay_bucket] = "En avance (>3 j)" then 1
        else if [delay_bucket] = "A l'heure" then 2
        else if [delay_bucket] = "Retard 1-3 j" then 3
        else if [delay_bucket] = "Retard 4-7 j" then 4
        else if [delay_bucket] = "Retard 8-14 j" then 5
        else if [delay_bucket] = "Retard >14 j" then 6
        else 7, Int64.Type),
    RemovedUnused = Table.RemoveColumns(AddDelaySort, {
        "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date"
    }),
    RenamedCols = Table.RenameColumns(RemovedUnused, {{"order_purchase_timestamp", "purchase_timestamp"}})
in
    RenamedCols""",

    "Fact_Order_Items": """let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\\olist_order_items_dataset.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedCols = Table.TransformColumnTypes(PromotedHeaders, {
        {"order_id", type text},
        {"order_item_id", Int64.Type},
        {"product_id", type text},
        {"seller_id", type text},
        {"shipping_limit_date", type datetime},
        {"price", type number},
        {"freight_value", type number}
    }, "en-US"),
    RemovedUnused = Table.RemoveColumns(TypedCols, {"shipping_limit_date"}),
    AddItemTotal = Table.AddColumn(RemovedUnused, "item_total", each [price] + [freight_value], type number),
    Deduplicated = Table.Distinct(AddItemTotal, {"order_id", "order_item_id"})
in
    Deduplicated""",

    "Fact_Payments": """let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\\olist_order_payments_dataset.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedCols = Table.TransformColumnTypes(PromotedHeaders, {
        {"order_id", type text},
        {"payment_sequential", Int64.Type},
        {"payment_type", type text},
        {"payment_installments", Int64.Type},
        {"payment_value", type number}
    }, "en-US"),
    Deduplicated = Table.Distinct(TypedCols, {"order_id", "payment_sequential"})
in
    Deduplicated""",

    "Fact_Reviews": """let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\\olist_order_reviews_dataset.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedCols = Table.TransformColumnTypes(PromotedHeaders, {
        {"review_id", type text},
        {"order_id", type text},
        {"review_score", Int64.Type},
        {"review_comment_title", type text},
        {"review_comment_message", type text},
        {"review_creation_date", type datetime},
        {"review_answer_timestamp", type datetime}
    }, "en-US"),
    Deduplicated = Table.Distinct(TypedCols, {"review_id", "order_id"}),
    AddHasComment = Table.AddColumn(Deduplicated, "has_comment", each
        if ([review_comment_title] <> null and Text.Trim([review_comment_title]) <> "")
        or ([review_comment_message] <> null and Text.Trim([review_comment_message]) <> "")
        then 1 else 0, Int64.Type),
    AddCreationDate = Table.AddColumn(AddHasComment, "review_date", each Date.From([review_creation_date]), type date),
    AddAnswerDate = Table.AddColumn(AddCreationDate, "answer_date", each Date.From([review_answer_timestamp]), type date),
    RemovedUnused = Table.RemoveColumns(AddAnswerDate, {
        "review_comment_title", "review_comment_message",
        "review_creation_date", "review_answer_timestamp"
    })
in
    RemovedUnused""",
}


MEASURES = [
    ("Total Revenue", "Chiffre d'affaires des commandes livrees hors fret (BRL)", "Ventes", "#,##0.00", "CALCULATE ( SUM ( 'Fact_Order_Items'[price] ), 'Fact_Orders'[order_status] = \"delivered\" )"),
    ("Total Orders", "Nombre de commandes livrees distinctes", "Ventes", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[order_status] = \"delivered\" )"),
    ("Average Order Value", "Panier moyen par commande livree (BRL)", "Ventes", "#,##0.00", "DIVIDE ( [Total Revenue], [Total Orders], BLANK () )"),
    ("Gross Order Value", "Valeur brute commandes livrees (CA plus fret, BRL)", "Ventes", "#,##0.00", "[Total Revenue] + [Total Freight]"),
    ("Cancellation Rate %", "Part des commandes annulees sur le total", "Ventes", "0.00%", "DIVIDE ( CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[order_status] = \"canceled\" ), DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), BLANK () )"),
    ("Revenue PM", "Chiffre d'affaires du mois precedent (BRL)", "Temporel", "#,##0.00", "CALCULATE ( [Total Revenue], DATEADD ( 'Dim_Date'[date_key], -1, MONTH ) )"),
    ("Revenue MoM %", "Evolution mensuelle du chiffre d'affaires", "Temporel", "+0.0%;-0.0%;0.0%", "DIVIDE ( [Total Revenue] - [Revenue PM], [Revenue PM], BLANK () )"),
    ("Revenue YoY %", "Evolution annuelle du chiffre d'affaires (N vs N-1)", "Temporel", "+0.0%;-0.0%;0.0%", "VAR _py = CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Dim_Date'[date_key] ) ) RETURN DIVIDE ( [Total Revenue] - _py, _py, BLANK () )"),
    ("Unique Customers", "Clients uniques ayant une commande livree", "Clients", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Dim_Customer'[customer_unique_id] ), CROSSFILTER ( 'Fact_Orders'[customer_id], 'Dim_Customer'[customer_id], BOTH ), 'Fact_Orders'[order_status] = \"delivered\" )"),
    ("Repeat Customer Rate %", "Part des clients uniques ayant passe plus d'une commande livree", "Clients", "0.00%", "VAR _repeat = SUMX ( VALUES ( 'Dim_Customer'[customer_unique_id] ), VAR _cnt = CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), CROSSFILTER ( 'Fact_Orders'[customer_id], 'Dim_Customer'[customer_id], BOTH ), 'Fact_Orders'[order_status] = \"delivered\" ) RETURN IF ( _cnt > 1, 1, 0 ) ) RETURN DIVIDE ( _repeat, [Unique Customers], BLANK () )"),
    ("Revenue per Customer", "Chiffre d'affaires moyen par client unique (BRL)", "Clients", "#,##0.00", "DIVIDE ( [Total Revenue], [Unique Customers], BLANK () )"),
    ("Total Items Sold", "Nombre d'articles vendus sur commandes livrees", "Produits et Paiements", "#,##0", "CALCULATE ( COUNTROWS ( 'Fact_Order_Items' ), 'Fact_Orders'[order_status] = \"delivered\" )"),
    ("Active Sellers", "Nombre de vendeurs actifs distincts sur commandes livrees", "Produits et Paiements", "#,##0", "CALCULATE ( DISTINCTCOUNT ( 'Fact_Order_Items'[seller_id] ), 'Fact_Orders'[order_status] = \"delivered\" )"),
    ("Total Payments Value", "Montant total des paiements enregistres (BRL)", "Produits et Paiements", "#,##0.00", "SUM ( 'Fact_Payments'[payment_value] )"),
    ("Total Freight", "Cout total du fret sur commandes livrees (BRL)", "Logistique et Avis", "#,##0.00", "CALCULATE ( SUM ( 'Fact_Order_Items'[freight_value] ), 'Fact_Orders'[order_status] = \"delivered\" )"),
    ("Avg Delivery Days", "Delai moyen de livraison en jours (commandes livrees avec date)", "Logistique et Avis", "0.00", "CALCULATE ( AVERAGE ( 'Fact_Orders'[delivery_days] ), 'Fact_Orders'[is_delivered_with_date] = 1 )"),
    ("Late Delivery Rate %", "Part des commandes livrees apres la date estimee", "Logistique et Avis", "0.00%", "DIVIDE ( CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[is_delivered_with_date] = 1, 'Fact_Orders'[is_late] = 1 ), CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[is_delivered_with_date] = 1 ), BLANK () )"),
    ("Avg Review Score", "Note moyenne des avis clients (1 a 5)", "Logistique et Avis", "0.00", "AVERAGE ( 'Fact_Reviews'[review_score] )"),
]


def col_block(
    name: str,
    dtype: str,
    hidden: bool = False,
    is_key: bool = False,
    summarize: str = "none",
    fmt: str | None = None,
    sort_by: str | None = None,
) -> str:
    lines = [f"\tcolumn {name}", f"\t\tdataType: {dtype}"]
    if hidden:
        lines.append("\t\tisHidden")
    if is_key:
        lines.append("\t\tisKey")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines.append(f"\t\tsummarizeBy: {summarize}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: {sort_by}")
    lines.append(f"\t\tsourceColumn: {name}")
    return "\n".join(lines) + "\n"


def m_partition(table_name: str, m_code: str) -> str:
    indented = "\n".join(f"\t\t\t\t{line}" if line else "" for line in m_code.splitlines())
    return (
        f"\tpartition {table_name} = m\n"
        f"\t\tmode: import\n"
        f"\t\tsource =\n"
        f"{indented}\n"
    )


def table_tmdl(
    name: str,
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
    for c in cols:
        parts.append(
            col_block(
                c["name"],
                c["dtype"],
                hidden=c.get("hidden", False),
                is_key=c.get("key", False),
                summarize=c.get("sum", "none"),
                fmt=c.get("fmt"),
                sort_by=c.get("sort_by"),
            )
        )
    parts.append(m_partition(name, POWER_QUERIES[name]))
    return "\n".join(parts)


def build_measures_table() -> str:
    lines = ["table _Measures", f"\tlineageTag: {det_uuid('table:_Measures')}", ""]
    for m_name, desc, folder, fmt, expr in MEASURES:
        lines.extend([
            f"\t/// {desc}",
            f"\tmeasure '{m_name}' =",
            f"\t\t\t{expr}",
            f"\t\tformatString: {fmt}",
            f"\t\tdisplayFolder: {folder}",
            f"\t\tlineageTag: {det_uuid('measure:' + m_name)}",
            "",
        ])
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


def write_reference_scripts() -> None:
    PQ_DIR.mkdir(parents=True, exist_ok=True)
    for name, m_code in POWER_QUERIES.items():
        header = (
            f"// Power Query (M) — {name}\n"
            f'// Parametre : #"Source Folder" (exemple : C:\\olist_powerbi\\data\\raw)\n\n'
        )
        write_text(PQ_DIR / f"{name}.pq", header + m_code + "\n")

    dax_lines = [
        "/* Olist E-Commerce BI — Catalogue DAX (18 mesures) */",
        "/* Synchronise avec powerbi/Olist_BI.SemanticModel/definition/tables/_Measures.tmdl */",
        "",
    ]
    current_folder = ""
    for m_name, desc, folder, _fmt, expr in MEASURES:
        if folder != current_folder:
            current_folder = folder
            dax_lines.append(f"// --- {folder} ---")
        dax_lines.append(f"// {desc}")
        dax_lines.append(f"{m_name} =\n{expr}\n")
    write_text(DAX_DIR / "olist_measures.dax", "\n".join(dax_lines))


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
        "Dim_Customer",
        "Dim_Product",
        "Dim_Seller",
        "Dim_Payment_Type",
        "Fact_Orders",
        "Fact_Order_Items",
        "Fact_Payments",
        "Fact_Reviews",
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
    model_lines.extend(["", "ref expression 'Source Folder'", ""])
    write_text(def_dir / "model.tmdl", "\n".join(model_lines))

    # Single-backslash literal path in Power Query M
    write_text(
        def_dir / "expressions.tmdl",
        'expression \'Source Folder\' = "C:\\olist_powerbi\\data\\raw" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {det_uuid('expr:Source Folder')}\n",
    )

    rels = [
        ("Fact_Orders.purchase_date", "Dim_Date.date_key"),
        ("Fact_Orders.customer_id", "Dim_Customer.customer_id"),
        ("Fact_Order_Items.order_id", "Fact_Orders.order_id"),
        ("Fact_Order_Items.product_id", "Dim_Product.product_id"),
        ("Fact_Order_Items.seller_id", "Dim_Seller.seller_id"),
        ("Fact_Payments.order_id", "Fact_Orders.order_id"),
        ("Fact_Payments.payment_type", "Dim_Payment_Type.payment_type"),
        ("Fact_Reviews.order_id", "Fact_Orders.order_id"),
    ]
    rel_lines = []
    for frm, to in rels:
        rel_lines.append(f"relationship {det_uuid('rel:' + frm + '->' + to)}")
        rel_lines.append(f"\tfromColumn: {frm}")
        rel_lines.append(f"\ttoColumn: {to}")
        rel_lines.append("")
    write_text(def_dir / "relationships.tmdl", "\n".join(rel_lines))

    tables_dir = def_dir / "tables"
    write_text(
        tables_dir / "Dim_Date.tmdl",
        table_tmdl(
            "Dim_Date",
            [
                {"name": "date_key", "dtype": "dateTime", "key": True, "fmt": "Short Date"},
                {"name": "year", "dtype": "int64"},
                {"name": "quarter", "dtype": "string"},
                {"name": "month", "dtype": "int64", "hidden": True},
                {"name": "month_name", "dtype": "string", "sort_by": "month"},
                {"name": "year_month", "dtype": "string", "sort_by": "year_month_sort"},
                {"name": "year_month_sort", "dtype": "int64", "hidden": True},
                {"name": "day_of_week", "dtype": "int64", "hidden": True},
                {"name": "is_weekend", "dtype": "int64", "hidden": True},
                {"name": "is_complete_month", "dtype": "int64"},
            ],
            data_category="Time",
            extra_blocks=(
                "\thierarchy 'Calendrier'\n\n"
                "\t\tlevel Annee\n\t\t\tcolumn: year\n\n"
                "\t\tlevel Trimestre\n\t\t\tcolumn: quarter\n\n"
                "\t\tlevel Mois\n\t\t\tcolumn: year_month"
            ),
        ),
    )
    write_text(
        tables_dir / "Dim_Customer.tmdl",
        table_tmdl(
            "Dim_Customer",
            [
                {"name": "customer_id", "dtype": "string", "key": True, "hidden": True},
                {"name": "customer_unique_id", "dtype": "string"},
                {"name": "zip_code_prefix", "dtype": "string"},
                {"name": "customer_city", "dtype": "string"},
                {"name": "customer_state", "dtype": "string"},
                {"name": "macro_region", "dtype": "string"},
            ],
        ),
    )
    write_text(
        tables_dir / "Dim_Seller.tmdl",
        table_tmdl(
            "Dim_Seller",
            [
                {"name": "seller_id", "dtype": "string", "key": True},
                {"name": "zip_code_prefix", "dtype": "string"},
                {"name": "seller_city", "dtype": "string"},
                {"name": "seller_state", "dtype": "string"},
                {"name": "macro_region", "dtype": "string"},
            ],
        ),
    )
    write_text(
        tables_dir / "Dim_Product.tmdl",
        table_tmdl(
            "Dim_Product",
            [
                {"name": "product_id", "dtype": "string", "key": True, "hidden": True},
                {"name": "category_pt", "dtype": "string"},
                {"name": "category_en", "dtype": "string"},
                {"name": "product_photos_qty", "dtype": "int64"},
                {"name": "product_weight_g", "dtype": "double"},
                {"name": "product_length_cm", "dtype": "double"},
                {"name": "product_height_cm", "dtype": "double"},
                {"name": "product_width_cm", "dtype": "double"},
                {"name": "product_volume_cm3", "dtype": "double"},
            ],
        ),
    )
    write_text(
        tables_dir / "Dim_Payment_Type.tmdl",
        table_tmdl(
            "Dim_Payment_Type",
            [
                {"name": "payment_type", "dtype": "string", "key": True, "hidden": True},
                {"name": "payment_label_fr", "dtype": "string"},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Orders.tmdl",
        table_tmdl(
            "Fact_Orders",
            [
                {"name": "order_id", "dtype": "string", "key": True},
                {"name": "customer_id", "dtype": "string", "hidden": True},
                {"name": "order_status", "dtype": "string"},
                {"name": "purchase_timestamp", "dtype": "dateTime", "hidden": True},
                {"name": "purchase_date", "dtype": "dateTime", "hidden": True},
                {"name": "delivered_date", "dtype": "dateTime", "hidden": True},
                {"name": "estimated_date", "dtype": "dateTime", "hidden": True},
                {"name": "is_delivered_with_date", "dtype": "int64", "hidden": True},
                {"name": "delivery_days", "dtype": "double"},
                {"name": "estimated_days", "dtype": "double"},
                {"name": "delay_days", "dtype": "int64"},
                {"name": "is_late", "dtype": "int64", "hidden": True},
                {"name": "delay_bucket", "dtype": "string", "sort_by": "delay_bucket_sort"},
                {"name": "delay_bucket_sort", "dtype": "int64", "hidden": True},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Order_Items.tmdl",
        table_tmdl(
            "Fact_Order_Items",
            [
                {"name": "order_id", "dtype": "string", "hidden": True},
                {"name": "order_item_id", "dtype": "int64", "hidden": True},
                {"name": "product_id", "dtype": "string", "hidden": True},
                {"name": "seller_id", "dtype": "string", "hidden": True},
                {"name": "price", "dtype": "double"},
                {"name": "freight_value", "dtype": "double"},
                {"name": "item_total", "dtype": "double"},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Payments.tmdl",
        table_tmdl(
            "Fact_Payments",
            [
                {"name": "order_id", "dtype": "string", "hidden": True},
                {"name": "payment_sequential", "dtype": "int64", "hidden": True},
                {"name": "payment_type", "dtype": "string", "hidden": True},
                {"name": "payment_installments", "dtype": "int64"},
                {"name": "payment_value", "dtype": "double"},
            ],
        ),
    )
    write_text(
        tables_dir / "Fact_Reviews.tmdl",
        table_tmdl(
            "Fact_Reviews",
            [
                {"name": "review_id", "dtype": "string", "hidden": True},
                {"name": "order_id", "dtype": "string", "hidden": True},
                {"name": "review_score", "dtype": "int64"},
                {"name": "has_comment", "dtype": "int64"},
                {"name": "review_date", "dtype": "dateTime"},
                {"name": "answer_date", "dtype": "dateTime"},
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
) -> dict:
    visual_obj: dict = {
        "visualType": vtype,
        "query": {"queryState": query_state},
        "drillFilterOtherVisuals": True,
    }
    if title:
        escaped_title = title.replace("'", "''")
        visual_obj["visualContainerObjects"] = {
            "title": [
                {
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{escaped_title}'"}}},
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
    w: int = 296,
    h: int = 104,
) -> dict:
    return vis_container(
        name, x, y, z, w, h, tab, "card",
        {"Values": {"projections": [field_msr(measure_name)]}},
        title=label,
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

    theme_path = REP_DIR / "StaticResources" / "RegisteredResources" / "OlistTheme.json"
    write_json(
        theme_path,
        {
            "name": "Olist Simple Academic",
            "dataColors": ["#0F4C81", "#2B7A78", "#D9534F", "#E09F3E", "#4F81BD", "#64748B", "#3A86FF", "#9B5DE5"],
            "background": "#F5F7FA",
            "foreground": "#1E293B",
            "tableAccent": "#0F4C81",
            "good": "#2B7A78",
            "neutral": "#E09F3E",
            "bad": "#D9534F",
            "textClasses": {
                "title": {"fontFace": "Segoe UI Semibold", "fontSize": 11, "color": "#0F4C81"},
                "header": {"fontFace": "Segoe UI Semibold", "fontSize": 10, "color": "#1E293B"},
                "label": {"fontFace": "Segoe UI", "fontSize": 9, "color": "#475569"},
                "callout": {"fontFace": "Segoe UI Bold", "fontSize": 22, "color": "#0F4C81"},
            },
            "visualStyles": {
                "*": {
                    "*": {
                        "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                        "border": [{"show": True, "color": {"solid": {"color": "#D6DEE8"}}, "radius": 6, "width": 1}],
                        "dropShadow": [{"show": False}],
                        "title": [{"show": True, "fontColor": {"solid": {"color": "#0F4C81"}}, "fontSize": 11, "fontFamily": "Segoe UI Semibold", "alignment": "left"}],
                    }
                },
                "card": {
                    "*": {
                        "categoryLabels": [{"show": False}],
                        "labels": [{"fontSize": 22, "fontFamily": "Segoe UI Bold", "color": {"solid": {"color": "#0F4C81"}}}],
                    }
                },
                "slicer": {
                    "*": {
                        "header": [{"show": True, "fontColor": {"solid": {"color": "#0F4C81"}}, "textSize": 9}],
                        "items": [{"fontColor": {"solid": {"color": "#1E293B"}}, "textSize": 9}],
                    }
                },
                "tableEx": {
                    "*": {
                        "grid": [{"gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": "#E2E8F0"}}, "rowPadding": 4}],
                        "columnHeaders": [{"fontColor": {"solid": {"color": "#FFFFFF"}}, "backColor": {"solid": {"color": "#0F4C81"}}, "fontSize": 9}],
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
            "Vue d'ensemble",
            [
                vis_container("v01SlicerYear", 24, 16, 500, 180, 56, 0, "slicer", {"Values": {"projections": [field_col("Dim_Date", "year")]}}, title="Annee"),
                vis_container("v02SlicerRegion", 216, 16, 501, 220, 56, 1, "slicer", {"Values": {"projections": [field_col("Dim_Customer", "macro_region")]}}, title="Region"),
                kpi_card("v03KpiRevenue", 24, 86, 1000, 2, "Total Revenue", "CA livre (BRL)"),
                kpi_card("v04KpiOrders", 336, 86, 1001, 3, "Total Orders", "Commandes livrees"),
                kpi_card("v05KpiAov", 648, 86, 1002, 4, "Average Order Value", "Panier moyen (BRL)"),
                kpi_card("v06KpiCancel", 960, 86, 1003, 5, "Cancellation Rate %", "Taux annulation"),
                vis_container(
                    "v07LineMonthlyGmv", 24, 206, 2000, 748, 244, 6, "lineChart",
                    {
                        "Category": {"projections": [field_col("Dim_Date", "year_month")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="Evolution mensuelle du chiffre d'affaires livre",
                ),
                vis_container(
                    "v08DonutPayments", 788, 206, 2001, 468, 244, 7, "donutChart",
                    {
                        "Category": {"projections": [field_col("Dim_Payment_Type", "payment_label_fr")]},
                        "Y": {"projections": [field_msr("Total Payments Value")]},
                    },
                    title="Repartition des paiements par mode",
                ),
                vis_container(
                    "v09BarRegion", 24, 464, 2002, 608, 236, 8, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Customer", "macro_region")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="CA livre par macro-region",
                ),
                vis_container(
                    "v10BarRegion", 648, 464, 2003, 608, 236, 9, "clusteredBarChart",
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
            "Clients",
            [
                vis_container("v01SlicerYear", 24, 16, 500, 180, 56, 0, "slicer", {"Values": {"projections": [field_col("Dim_Date", "year")]}}, title="Annee"),
                vis_container("v02SlicerState", 216, 16, 501, 220, 56, 1, "slicer", {"Values": {"projections": [field_col("Dim_Customer", "customer_state")]}}, title="Etat"),
                kpi_card("v03KpiCust", 24, 86, 1000, 2, "Unique Customers", "Clients uniques livres"),
                kpi_card("v04KpiRepeat", 336, 86, 1001, 3, "Repeat Customer Rate %", "Taux clients recurrents"),
                kpi_card("v05KpiRevCust", 648, 86, 1002, 4, "Revenue per Customer", "CA moyen par client (BRL)"),
                kpi_card("v06KpiOrders", 960, 86, 1003, 5, "Total Orders", "Commandes livrees"),
                vis_container(
                    "v07BarCustState", 24, 206, 2000, 608, 244, 6, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Customer", "customer_state")]},
                        "Y": {"projections": [field_msr("Unique Customers")]},
                    },
                    title="Clients uniques par Etat",
                ),
                vis_container(
                    "v08DonutRegion", 648, 206, 2001, 608, 244, 7, "donutChart",
                    {
                        "Category": {"projections": [field_col("Dim_Customer", "macro_region")]},
                        "Y": {"projections": [field_msr("Unique Customers")]},
                    },
                    title="Clients uniques par macro-region",
                ),
                vis_container(
                    "v09TableCities", 24, 464, 2002, 1232, 236, 8, "tableEx",
                    {
                        "Values": {
                            "projections": [
                                field_col("Dim_Customer", "customer_city"),
                                field_col("Dim_Customer", "customer_state"),
                                field_col("Dim_Customer", "macro_region"),
                                field_msr("Unique Customers"),
                                field_msr("Total Orders"),
                                field_msr("Total Revenue"),
                            ]
                        }
                    },
                    title="Detail clientele par ville",
                ),
            ],
        ),
        (
            "pg03ProductsSellers",
            "Produits et Vendeurs",
            [
                vis_container("v01SlicerYear", 24, 16, 500, 180, 56, 0, "slicer", {"Values": {"projections": [field_col("Dim_Date", "year")]}}, title="Annee"),
                vis_container("v02SlicerCat", 216, 16, 501, 260, 56, 1, "slicer", {"Values": {"projections": [field_col("Dim_Product", "category_en")]}}, title="Categorie"),
                kpi_card("v03KpiItems", 24, 86, 1000, 2, "Total Items Sold", "Articles vendus"),
                kpi_card("v04KpiSellers", 336, 86, 1001, 3, "Active Sellers", "Vendeurs actifs"),
                kpi_card("v05KpiRev", 648, 86, 1002, 4, "Total Revenue", "CA livre (BRL)"),
                kpi_card("v06KpiFreight", 960, 86, 1003, 5, "Total Freight", "Cout total fret (BRL)"),
                vis_container(
                    "v07BarTopCat", 24, 206, 2000, 608, 244, 6, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Product", "category_en")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="Top categories par chiffre d'affaires",
                ),
                vis_container(
                    "v08ColSellerState", 648, 206, 2001, 608, 244, 7, "clusteredColumnChart",
                    {
                        "Category": {"projections": [field_col("Dim_Seller", "seller_state")]},
                        "Y": {"projections": [field_msr("Total Revenue")]},
                    },
                    title="CA par Etat vendeur",
                ),
                vis_container(
                    "v09TableSellers", 24, 464, 2002, 1232, 236, 8, "tableEx",
                    {
                        "Values": {
                            "projections": [
                                field_col("Dim_Seller", "seller_id"),
                                field_col("Dim_Seller", "seller_city"),
                                field_col("Dim_Seller", "seller_state"),
                                field_msr("Total Items Sold"),
                                field_msr("Total Revenue"),
                                field_msr("Total Freight"),
                            ]
                        }
                    },
                    title="Performance des vendeurs",
                ),
            ],
        ),
        (
            "pg04Logistics",
            "Logistique et Avis",
            [
                vis_container("v01SlicerYear", 24, 16, 500, 180, 56, 0, "slicer", {"Values": {"projections": [field_col("Dim_Date", "year")]}}, title="Annee"),
                vis_container("v02SlicerRegion", 216, 16, 501, 220, 56, 1, "slicer", {"Values": {"projections": [field_col("Dim_Customer", "macro_region")]}}, title="Region"),
                kpi_card("v03KpiDeliv", 24, 86, 1000, 2, "Avg Delivery Days", "Delai moyen (jours)"),
                kpi_card("v04KpiLate", 336, 86, 1001, 3, "Late Delivery Rate %", "Taux de retard"),
                kpi_card("v05KpiFreight", 648, 86, 1002, 4, "Total Freight", "Cout total fret (BRL)"),
                kpi_card("v06KpiScore", 960, 86, 1003, 5, "Avg Review Score", "Note moyenne / 5"),
                vis_container(
                    "v07ColDelayReview", 24, 206, 2000, 608, 244, 6, "clusteredColumnChart",
                    {
                        "Category": {"projections": [field_col("Fact_Orders", "delay_bucket")]},
                        "Y": {"projections": [field_msr("Avg Review Score")]},
                    },
                    title="Note moyenne selon le delai de livraison",
                ),
                vis_container(
                    "v08BarLateState", 648, 206, 2001, 608, 244, 7, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Customer", "customer_state")]},
                        "Y": {"projections": [field_msr("Late Delivery Rate %")]},
                    },
                    title="Taux de retard par Etat",
                ),
                vis_container(
                    "v09BarDeliveryState", 24, 464, 2002, 608, 236, 8, "clusteredBarChart",
                    {
                        "Category": {"projections": [field_col("Dim_Customer", "customer_state")]},
                        "Y": {"projections": [field_msr("Avg Delivery Days")]},
                    },
                    title="Delai moyen de livraison par Etat (jours)",
                ),
                vis_container(
                    "v10TableStateLog", 648, 464, 2003, 608, 236, 9, "tableEx",
                    {
                        "Values": {
                            "projections": [
                                field_col("Dim_Customer", "customer_state"),
                                field_msr("Total Orders"),
                                field_msr("Avg Delivery Days"),
                                field_msr("Late Delivery Rate %"),
                                field_msr("Avg Review Score"),
                            ]
                        }
                    },
                    title="Synthese logistique par Etat",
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
    if (REP_DIR / "definition" / "pages").exists():
        shutil.rmtree(REP_DIR / "definition" / "pages")
    if (SM_DIR / "definition" / "tables").exists():
        shutil.rmtree(SM_DIR / "definition" / "tables")
    if PQ_DIR.exists():
        shutil.rmtree(PQ_DIR)
    write_json(
        PBI_DIR / "Olist_BI.pbip",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "Olist_BI.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    write_reference_scripts()
    build_semantic_model()
    build_report()
    print(f"Generated simplified PBIP project at {PBI_DIR / 'Olist_BI.pbip'}")


if __name__ == "__main__":
    main()
