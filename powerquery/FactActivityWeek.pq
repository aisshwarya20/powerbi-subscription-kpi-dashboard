// FactActivityWeek: one row per customer per week (Monday start) with any app activity.
let
    Source   = Csv.Document(File.Contents(DataFolder & "FactActivityWeek.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"WeekStart", type date}, {"CustomerKey", Int64.Type}, {"Sessions", Int64.Type},
                   {"Workouts", Int64.Type}, {"ActiveMinutes", Int64.Type}})
in
    Typed
