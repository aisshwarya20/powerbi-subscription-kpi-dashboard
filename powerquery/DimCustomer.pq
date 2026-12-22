// DimCustomer: one row per trial sign-up.
// Steps: load, set types, merge in the channel name (flattens the
// snowflake into a clean star), add a Customer Type column, drop columns
// the model doesn't use.
let
    Source    = Csv.Document(File.Contents(DataFolder & "DimCustomer.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // trial-only customers have empty plan and paid dates: make them proper nulls first
    Blanks    = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, {"PlanKey", "PaidStartDate", "CohortMonth"}),
    Typed     = Table.TransformColumnTypes(Blanks, {
                    {"CustomerKey", Int64.Type}, {"SignupDate", type date}, {"Province", type text},
                    {"AgeBand", type text}, {"Platform", type text}, {"ChannelKey", Int64.Type},
                    {"PlanKey", Int64.Type}, {"PaidStartDate", type date}, {"CohortMonth", type date}}, "en-US"),
    Merged    = Table.NestedJoin(Typed, {"ChannelKey"}, DimChannel, {"ChannelKey"}, "Channel", JoinKind.LeftOuter),
    Expanded  = Table.ExpandTableColumn(Merged, "Channel", {"ChannelName", "ChannelGroup"}, {"Channel", "Channel Group"}),
    CustType  = Table.AddColumn(Expanded, "Customer Type", each if [PaidStartDate] = null then "Trial only" else "Paid", type text),
    Removed   = Table.RemoveColumns(CustType, {"ChannelKey", "PlanKey"})
in
    Removed
