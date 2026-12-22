// DimChannel: staging query only. It is merged into DimCustomer, so
// right-click it in Power Query and untick "Enable load".
let
    Source   = Csv.Document(File.Contents(DataFolder & "DimChannel.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"ChannelKey", Int64.Type}, {"ChannelName", type text}, {"ChannelGroup", type text}})
in
    Typed
