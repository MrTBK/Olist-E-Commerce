// Power Query (M) — Dim_Date
// Parametre : #"Source Folder" (exemple : C:\olist_powerbi\data\raw)

let
    StartDate = #date(2016, 9, 1),
    EndDate = #date(2018, 10, 31),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    ToTable = Table.FromList(DateList, Splitter.SplitByNothing(), {"date_key"}),
    TypedDate = Table.TransformColumnTypes(ToTable, {{"date_key", type date}}),
    AddYear = Table.AddColumn(TypedDate, "year", each Date.Year([date_key]), Int64.Type),
    AddQuarter = Table.AddColumn(AddYear, "quarter", each "T" & Text.From(Date.QuarterOfYear([date_key])), type text),
    AddMonth = Table.AddColumn(AddQuarter, "month", each Date.Month([date_key]), Int64.Type),
    AddMonthName = Table.AddColumn(AddMonth, "month_name", each Date.MonthName([date_key], "fr-FR"), type text),
    AddYearMonth = Table.AddColumn(AddMonthName, "year_month", each Date.ToText([date_key], "yyyy-MM"), type text),
    AddYearMonthSort = Table.AddColumn(AddYearMonth, "year_month_sort", each Date.Year([date_key]) * 100 + Date.Month([date_key]), Int64.Type),
    AddDayOfWeek = Table.AddColumn(AddYearMonthSort, "day_of_week", each Date.DayOfWeek([date_key], Day.Monday) + 1, Int64.Type),
    AddIsWeekend = Table.AddColumn(AddDayOfWeek, "is_weekend", each if Date.DayOfWeek([date_key], Day.Monday) >= 5 then 1 else 0, Int64.Type),
    AddCompleteMonth = Table.AddColumn(AddIsWeekend, "is_complete_month", each if [date_key] >= #date(2017, 1, 1) and [date_key] <= #date(2018, 8, 31) then 1 else 0, Int64.Type)
in
    AddCompleteMonth
