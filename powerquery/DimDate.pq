// DimDate: calendar table built in Power Query (no CSV needed).
// Full calendar years so time intelligence works; InDataRange flags the
// dates that have data (Jan 2024 - Jun 2025) so pages can filter to them.
let
    StartDate   = #date(2024, 1, 1),
    EndDate     = #date(2025, 12, 31),
    DataEnd     = #date(2025, 6, 30),
    DayCount    = Duration.Days(EndDate - StartDate) + 1,
    Dates       = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    AsTable     = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}),
    Typed       = Table.TransformColumnTypes(AsTable, {{"Date", type date}}),
    Year        = Table.AddColumn(Typed, "Year", each Date.Year([Date]), Int64.Type),
    Quarter     = Table.AddColumn(Year, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    MonthNumber = Table.AddColumn(Quarter, "MonthNumber", each Date.Month([Date]), Int64.Type),
    MonthName   = Table.AddColumn(MonthNumber, "MonthName", each Date.ToText([Date], [Format = "MMM", Culture = "en-US"]), type text),
    YearMonth   = Table.AddColumn(MonthName, "YearMonth", each Date.ToText([Date], [Format = "yyyy-MM", Culture = "en-US"]), type text),
    MonthStart  = Table.AddColumn(YearMonth, "MonthStart", each Date.StartOfMonth([Date]), type date),
    WeekStart   = Table.AddColumn(MonthStart, "WeekStart", each Date.StartOfWeek([Date], Day.Monday), type date),
    DayOfWeek   = Table.AddColumn(WeekStart, "DayOfWeek", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type),
    IsWeekend   = Table.AddColumn(DayOfWeek, "IsWeekend", each [DayOfWeek] >= 6, type logical),
    InDataRange = Table.AddColumn(IsWeekend, "InDataRange", each [Date] <= DataEnd, type logical)
in
    InDataRange
