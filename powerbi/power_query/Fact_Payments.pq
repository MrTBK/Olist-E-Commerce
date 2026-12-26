// Power Query (M) — Fact_Payments
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\olist_order_payments_dataset.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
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
    Deduplicated
