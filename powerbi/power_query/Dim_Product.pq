// Power Query (M) — Dim_Product
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    Source = Csv.Document(File.Contents(#"Source Folder" & "\olist_products_dataset.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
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
    TransSource = Csv.Document(File.Contents(#"Source Folder" & "\product_category_name_translation.csv"), [Delimiter=",", Columns=2, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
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
    Deduplicated
