// Power Query (M) — Dim_Payment_Type
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\olist_order_payments_dataset.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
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
    AddLabel
