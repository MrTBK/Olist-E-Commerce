// Power Query (M) — Fact_Order_Items
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\olist_order_items_dataset.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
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
    Deduplicated
