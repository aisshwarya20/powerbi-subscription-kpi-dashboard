// FactFunnelEvents: one row per customer per funnel step reached.
// SignupDate is kept so the funnel can be read by sign-up cohort
// (inactive relationship, switched on in DAX with USERELATIONSHIP).
let
    Source   = Csv.Document(File.Contents(DataFolder & "FactFunnelEvents.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"CustomerKey", Int64.Type}, {"StepKey", Int64.Type},
                   {"EventDate", type date}, {"SignupDate", type date}})
in
    Typed
