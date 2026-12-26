// Power Query (M) — Fact_Reviews
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\olist_order_reviews_dataset.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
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
    RemovedUnused
