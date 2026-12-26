// Power Query (M) — Fact_Orders
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\olist_orders_dataset.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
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
    RenamedCols
