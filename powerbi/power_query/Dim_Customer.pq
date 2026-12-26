// Power Query (M) — Dim_Customer
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\olist_customers_dataset.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    RenamedCols = Table.RenameColumns(PromotedHeaders, {
        {"customer_zip_code_prefix", "zip_code_prefix"}
    }),
    TypedCols = Table.TransformColumnTypes(RenamedCols, {
        {"customer_id", type text},
        {"customer_unique_id", type text},
        {"zip_code_prefix", type text},
        {"customer_city", type text},
        {"customer_state", type text}
    }, "en-US"),
    PaddedZip = Table.TransformColumns(TypedCols, {
        {"zip_code_prefix", each Text.PadStart(Text.Trim(_), 5, "0"), type text},
        {"customer_city", each Text.Proper(Text.Trim(_)), type text},
        {"customer_state", each Text.Upper(Text.Trim(_)), type text}
    }),
    AddRegion = Table.AddColumn(PaddedZip, "macro_region", each if List.Contains({"AC","AM","AP","PA","RO","RR","TO"}, [customer_state]) then "Nord" else if List.Contains({"AL","BA","CE","MA","PB","PE","PI","RN","SE"}, [customer_state]) then "Nord-Est" else if List.Contains({"DF","GO","MS","MT"}, [customer_state]) then "Centre-Ouest" else if List.Contains({"ES","MG","RJ","SP"}, [customer_state]) then "Sud-Est" else if List.Contains({"PR","RS","SC"}, [customer_state]) then "Sud" else "Autre", type text),
    Deduplicated = Table.Distinct(AddRegion, {"customer_id"})
in
    Deduplicated
