// Power Query (M) — Reference Scripts for Olist E-Commerce BI
// Parameter: #"Source Folder" (Text), e.g., "C:\path\to\powerbi\data\warehouse"
// Also embedded directly inside powerbi/Olist_BI.SemanticModel/definition/tables/*.tmdl

// ===== Query: Fact_Orders =====
let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\Fact_Orders.csv"), [Delimiter=",", Columns=18, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {
        {"order_id", type text},
        {"customer_id", type text},
        {"order_status", type text},
        {"purchase_date", type date},
        {"purchase_timestamp", type datetime},
        {"approved_date", type date},
        {"carrier_date", type date},
        {"delivered_date", type date},
        {"estimated_date", type date},
        {"order_year_month", type text},
        {"approval_hours", type number},
        {"carrier_handoff_days", type number},
        {"delivery_days", type number},
        {"estimated_days", type number},
        {"delay_days", Int64.Type},
        {"is_delivered", Int64.Type},
        {"is_late", Int64.Type},
        {"delay_bucket", type text}
    }, "en-US"),
    RemovedDuplicates = Table.Distinct(ChangedTypes, {"order_id"})
in
    RemovedDuplicates
