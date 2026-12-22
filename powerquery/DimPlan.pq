let
    Source   = Csv.Document(File.Contents(DataFolder & "DimPlan.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"PlanKey", Int64.Type}, {"PlanName", type text}, {"BillingPeriod", type text},
                   {"ListPriceCAD", Currency.Type}, {"MonthlyRevenueCAD", Currency.Type}}, "en-US")
in
    Typed
