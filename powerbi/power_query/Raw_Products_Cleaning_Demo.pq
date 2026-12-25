// Power Query (M) — Raw-to-Clean Transformation Example (for university ETL documentation)
// Demonstrates cleaning raw Olist CSVs directly in Power Query if connecting to data/raw/
let
    Source = Csv.Document(File.Contents(#"Raw Folder" & "\olist_products_dataset.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    // Fix upstream Olist spelling typos
    RenamedTypos = Table.RenameColumns(PromotedHeaders, {
        {"product_name_lenght", "product_name_length"},
        {"product_description_lenght", "product_description_length"}
    }),
    // Replace missing categories with explicit sentinel
    ReplacedNullCategory = Table.ReplaceValue(RenamedTypos, "", "unknown", Replacer.ReplaceValue, {"product_category_name"}),
    Typed = Table.TransformColumnTypes(ReplacedNullCategory, {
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
    // Replace numeric nulls with 0 for dimensions
    ReplacedNullNums = Table.ReplaceValue(Typed, null, 0, Replacer.ReplaceValue, {"product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm", "product_photos_qty", "product_name_length", "product_description_length"}),
    // Merge English category translation
    MergedTranslation = Table.NestedJoin(ReplacedNullNums, {"product_category_name"}, #"Raw Category Translation", {"product_category_name"}, "Trans", JoinKind.LeftOuter),
    ExpandedTranslation = Table.ExpandTableColumn(MergedTranslation, "Trans", {"product_category_name_english"}, {"category_en_raw"}),
    AddedCategoryEn = Table.AddColumn(ExpandedTranslation, "category_en", each if [category_en_raw] <> null then [category_en_raw] else if [product_category_name] = "pc_gamer" then "pc_gamer" else if [product_category_name] = "portateis_cozinha_e_preparadores_de_alimentos" then "small_kitchen_appliances" else [product_category_name], type text),
    RemovedHelper = Table.RemoveColumns(AddedCategoryEn, {"category_en_raw"}),
    AddedVolume = Table.AddColumn(RemovedHelper, "product_volume_cm3", each [product_length_cm] * [product_height_cm] * [product_width_cm], type number),
    Deduplicated = Table.Distinct(AddedVolume, {"product_id"})
in
    Deduplicated
