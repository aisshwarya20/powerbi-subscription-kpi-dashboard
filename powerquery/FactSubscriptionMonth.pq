// FactSubscriptionMonth: one row per paying customer per month subscribed.
// ActiveStart = subscribed on the 1st; IsNew = first paid month;
// IsChurned = cancelled during the month; ActiveEnd = still subscribed at month end.
let
    Source   = Csv.Document(File.Contents(DataFolder & "FactSubscriptionMonth.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"MonthStart", type date}, {"CustomerKey", Int64.Type}, {"PlanKey", Int64.Type},
                   {"ActiveStart", Int64.Type}, {"IsNew", Int64.Type}, {"IsChurned", Int64.Type},
                   {"ActiveEnd", Int64.Type}, {"MonthsSinceStart", Int64.Type}, {"MRR_CAD", Currency.Type}}, "en-US")
in
    Typed
