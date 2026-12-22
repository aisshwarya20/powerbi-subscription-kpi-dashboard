# Build guide: assemble the .pbix in Power BI Desktop

Everything except the .pbix file itself is in this repository. These steps turn it into a working report in about 1-2 hours. You need Power BI Desktop (free, Windows) from the Microsoft Store.

---

## Step 1 · Get the files

1. Download or clone this repository, for example to `C:\Users\YourName\Documents\powerbi-subscription-kpi-dashboard\`.
2. Check that `data\` holds 7 CSV files. If you want to regenerate them: `python scripts/generate_data.py`.

## Step 2 · Create the folder parameter

1. Open Power BI Desktop > **Blank report**.
2. **Home > Transform data** to open Power Query.
3. **Home > Manage Parameters > New Parameter**: Name `DataFolder`, Type **Text**, Current value = the full path of your `data` folder **ending with a backslash**, for example `C:\Users\YourName\Documents\powerbi-subscription-kpi-dashboard\data\`.

Why: every query builds its file path from this parameter, so moving the folder means changing one value, not seven queries.

## Step 3 · Add the queries

For each file in `powerquery/` (except `DataFolder.pq`):

1. **Home > New Source > Blank Query**.
2. **Home > Advanced Editor**, delete what's there, paste the file's contents, click **Done**.
3. Rename the query (right-click > Rename) to the file name without `.pq`: `DimDate`, `DimChannel`, `DimCustomer`, `DimPlan`, `DimFunnelStep`, `FactSubscriptionMonth`, `FactFunnelEvents`, `FactActivityWeek`.

Add `DimChannel` **before** `DimCustomer`, because DimCustomer merges it in.

Then right-click **DimChannel > untick Enable load** (it's only a staging step).

Check each query's preview: no red error rows, and dates showing as dates. In DimCustomer, trial-only rows should show `null` for PaidStartDate and CohortMonth.

Click **Close & Apply**.

## Step 4 · Mark the date table

**Table view** > select DimDate > **Table tools > Mark as date table** > choose the `Date` column. This lets `DATEADD` and other time-intelligence functions work.

Also in DimDate: select `MonthName` > **Column tools > Sort by column > MonthNumber**.

## Step 5 · Build the relationships

**Model view.** Power BI may auto-detect some; delete any that don't match this list, then drag to create the rest (each is many-to-one, single direction):

| Drag from | To |
|---|---|
| FactSubscriptionMonth[MonthStart] | DimDate[Date] |
| FactActivityWeek[WeekStart] | DimDate[Date] |
| FactFunnelEvents[EventDate] | DimDate[Date] |
| FactFunnelEvents[SignupDate] | DimDate[Date] **then double-click it and untick "Make this relationship active"** |
| each fact's CustomerKey | DimCustomer[CustomerKey] |
| FactSubscriptionMonth[PlanKey] | DimPlan[PlanKey] |
| FactFunnelEvents[StepKey] | DimFunnelStep[StepKey] |

The inactive one shows as a dotted line. Full reasoning: `docs/data_model.md`.

In DimFunnelStep: select `StepName` > **Sort by column > StepOrder**.

## Step 6 · Add the measures

1. **Home > Enter data**, name the table `_Measures`, load it (one empty column is fine; delete it after you add the first measure).
2. **Modeling > New table** and paste the `MonthsSince = ...` definition from `dax/measures.dax`.
3. For each measure in `dax/measures.dax`: select `_Measures`, **New measure**, paste one definition (from the name to the end of the expression), press Enter.
4. Set formats (Measure tools): currency for MRR, ARR, ARPU, Churned MRR, MRR Previous Month; percentage for every "Rate", "%", Stickiness and Cohort Retention %; whole number for counts.
5. Set **Display folder** (Model view > Properties) to the bracketed folder names in the DAX file: Subscribers, Revenue, Acquisition & Activation, Engagement, Cohorts, Labels.

## Step 7 · Check the numbers before building visuals

Make a quick test page with a table visual and a month slicer, and compare against `docs/expected_values.md`:

* Slicer June 2025: Active Subscribers **1,533**, MRR **$24,323.36**, Monthly Churn Rate **4.36%**, MRR MoM % **7.74%**.
* Year 2024: New Subscribers **1,239**, Monthly Churn Rate **4.09%**.
* No filter: Trial Sign-ups **9,000**, Activation Rate **28.1%**, Trial-to-Paid Rate **22.8%**, Paid Rate if Activated **54.2%**.
* Matrix CohortMonth × MonthsSinceStart: Jan 2024 cohort at month 12 = **66.1%**.

If something is off: a relationship is usually missing or active when it shouldn't be, or DimDate isn't marked as a date table. Delete the test page when everything matches.

## Step 8 · Build the four pages

Follow `docs/dashboard_spec.md` page by page. The layout previews in `images/` show the intended arrangement. Tips:

* Use **View > Gridlines and Snap to grid** to align cards.
* Build one card, format it, then copy and paste it and swap the measure: much faster than formatting five.
* For the cohort matrix: **Format > Cell elements > Background colour > fx**, gradient on `Cohort Retention %`, and turn off totals.
* For trend charts that shouldn't react to the month slicer: select the slicer, **Format > Edit interactions**, click the "none" icon on the chart.

## Step 9 · Screenshots and publishing to GitHub

1. Save as `Pulsewave_Subscription_KPIs.pbix` in the repository root. It's about 2-5 MB, which is fine to commit.
2. Take a screenshot of each page (Windows: Win + Shift + S) and save them in `images/` as `pbi_page1_overview.png` and so on.
3. In `README.md`, replace the preview images with your screenshots and delete the line that says the previews are not Power BI screenshots.
4. Optional: **File > Export > Export to PDF** and commit the PDF, so people without Power BI can see the report.
5. Optional, for a portfolio link: Power BI Service > Publish to web gives a public link. Only do this with synthetic data like this, never with real company data.

## Step 10 · (Optional) Save as a Power BI Project

**File > Save as > Power BI Project (.pbip)** saves the model and report as text files (TMDL and JSON) that show up readably in GitHub diffs. That's a nice extra for a portfolio, but commit it only after you've opened it again to check it loads.
