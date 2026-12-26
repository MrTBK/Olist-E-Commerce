// Power Query (M) — Dim_Seller
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\olist_sellers_dataset.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    RenamedCols = Table.RenameColumns(PromotedHeaders, {
        {"seller_zip_code_prefix", "zip_code_prefix"}
    }),
    TypedCols = Table.TransformColumnTypes(RenamedCols, {
        {"seller_id", type text},
        {"zip_code_prefix", type text},
        {"seller_city", type text},
        {"seller_state", type text}
    }, "en-US"),
    Standardized = Table.TransformColumns(TypedCols, {
        {"zip_code_prefix", each Text.PadStart(Text.Trim(_), 5, "0"), type text},
        {"seller_city", each Text.Proper(Text.Trim(_)), type text},
        {"seller_state", each Text.Upper(Text.Trim(_)), type text}
    }),
    AddRegion = Table.AddColumn(Standardized, "macro_region", each if List.Contains({"AC","AM","AP","PA","RO","RR","TO"}, [seller_state]) then "Nord" else if List.Contains({"AL","BA","CE","MA","PB","PE","PI","RN","SE"}, [seller_state]) then "Nord-Est" else if List.Contains({"DF","GO","MS","MT"}, [seller_state]) then "Centre-Ouest" else if List.Contains({"ES","MG","RJ","SP"}, [seller_state]) then "Sud-Est" else if List.Contains({"PR","RS","SC"}, [seller_state]) then "Sud" else "Autre", type text),
    Deduplicated = Table.Distinct(AddRegion, {"seller_id"})
in
    Deduplicated
