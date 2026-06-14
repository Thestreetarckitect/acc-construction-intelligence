// ACC Construction Intelligence — Power Query M Connector
// Load CSVs from the data/output folder after running sync_all.py
// Usage: In Power BI Desktop → Get Data → Text/CSV (point to each file)
// OR use the custom functions below via Blank Query → Advanced Editor

let
    // Base path — update to match your machine
    OutputFolder = "C:\Users\llampkin\acc-construction-intelligence\data\output\",

    // ── Clash Summary ──────────────────────────────────────────────────────────
    LoadClashes = () =>
        let
            Source = Csv.Document(
                File.Contents(OutputFolder & "clash_summary.csv"),
                [Delimiter=",", Columns=null, Encoding=65001, QuoteStyle=QuoteStyle.None]
            ),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
            Typed = Table.TransformColumnTypes(Promoted, {
                {"total_clashes", Int64.Type},
                {"groups", Int64.Type}
            })
        in
            Typed,

    // ── Assets ────────────────────────────────────────────────────────────────
    LoadAssets = () =>
        let
            Source = Csv.Document(
                File.Contents(OutputFolder & "assets.csv"),
                [Delimiter=",", Columns=null, Encoding=65001, QuoteStyle=QuoteStyle.None]
            ),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
            Typed = Table.TransformColumnTypes(Promoted, {
                {"created_at", type datetimezone},
                {"updated_at", type datetimezone}
            })
        in
            Typed,

    // ── Issues ────────────────────────────────────────────────────────────────
    LoadIssues = () =>
        let
            Source = Csv.Document(
                File.Contents(OutputFolder & "issues.csv"),
                [Delimiter=",", Columns=null, Encoding=65001, QuoteStyle=QuoteStyle.None]
            ),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
            Typed = Table.TransformColumnTypes(Promoted, {
                {"comment_count", Int64.Type},
                {"attachment_count", Int64.Type},
                {"linked_document_count", Int64.Type},
                {"created_at", type datetimezone},
                {"updated_at", type datetimezone}
            })
        in
            Typed,

    // ── Schedule (4D) ─────────────────────────────────────────────────────────
    LoadSchedule = () =>
        let
            Source = Csv.Document(
                File.Contents(OutputFolder & "schedule.csv"),
                [Delimiter=",", Columns=null, Encoding=65001, QuoteStyle=QuoteStyle.None]
            ),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
            Typed = Table.TransformColumnTypes(Promoted, {
                {"percent_complete", type number},
                {"planned_start", type date},
                {"planned_finish", type date},
                {"actual_start", type date},
                {"actual_finish", type date},
                {"is_critical", type logical},
                {"is_milestone", type logical}
            })
        in
            Typed,

    // ── Cost Breakdown (5D) ───────────────────────────────────────────────────
    LoadCost = () =>
        let
            Source = Csv.Document(
                File.Contents(OutputFolder & "cost_breakdown.csv"),
                [Delimiter=",", Columns=null, Encoding=65001, QuoteStyle=QuoteStyle.None]
            ),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
            Typed = Table.TransformColumnTypes(Promoted, {
                {"budget_amount", Currency.Type},
                {"forecast_amount", Currency.Type},
                {"actual_amount", Currency.Type},
                {"committed_amount", Currency.Type},
                {"variance", Currency.Type}
            })
        in
            Typed,

    // ── 4D/5D Merged ─────────────────────────────────────────────────────────
    LoadTimelineMerged = () =>
        let
            Source = Csv.Document(
                File.Contents(OutputFolder & "timeline_merged.csv"),
                [Delimiter=",", Columns=null, Encoding=65001, QuoteStyle=QuoteStyle.None]
            ),
            Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
            Typed = Table.TransformColumnTypes(Promoted, {
                {"percent_complete", type number},
                {"planned_start", type date},
                {"planned_finish", type date},
                {"actual_start", type date},
                {"actual_finish", type date},
                {"cost_budget_amount", Currency.Type},
                {"cost_forecast_amount", Currency.Type},
                {"cost_actual_amount", Currency.Type},
                {"cost_variance", Currency.Type}
            })
        in
            Typed

in
    [
        LoadClashes = LoadClashes,
        LoadAssets = LoadAssets,
        LoadIssues = LoadIssues,
        LoadSchedule = LoadSchedule,
        LoadCost = LoadCost,
        LoadTimelineMerged = LoadTimelineMerged
    ]
