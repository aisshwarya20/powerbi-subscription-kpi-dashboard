let
    Source   = Csv.Document(File.Contents(DataFolder & "DimFunnelStep.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"StepKey", Int64.Type}, {"StepName", type text}, {"StepOrder", Int64.Type}})
in
    Typed
