# Walkthrough: how this project was built, step by step

This explains every step behind the project, so you can build the .pbix yourself, understand each measure, and explain the design in an interview. The click-by-click Power BI steps are in [docs/build_guide.md](docs/build_guide.md); this file explains the *why*.

---

## Step 1 · Start from the questions and define the KPIs

A dashboard fails when people argue about what a number means. So the KPIs were defined in writing before any data existed (see the KPI table in the README). The two definitions that cause the most arguments in real teams:

* **Churn rate:** cancellations in a month divided by subscribers *on the 1st of that month*. New subscribers can't cancel in their first paid month, so they're left out of the denominator. For a quarter or a year, the dashboard shows the *average monthly* churn rate, because a 3-month total would not be comparable with a 1-month number.
* **Active subscribers and MRR:** these are snapshots ("how many right now?"), so for a year they show the value at the end of the last month, not a sum of 12 months.

## Step 2 · Design a star schema

Three facts at three different grains, because the business processes are different:

| Fact | Grain | Process |
|---|---|---|
| FactSubscriptionMonth | customer × month | billing (monthly snapshot) |
| FactActivityWeek | customer × week | app usage |
| FactFunnelEvents | customer × funnel step | onboarding |

They share dimensions: DimDate, DimCustomer, DimPlan, DimFunnelStep. Two design choices worth explaining:

1. **The channel is merged into DimCustomer** in Power Query instead of being its own table off DimCustomer. That keeps a pure star (fact → dimension, never dimension → dimension), which is easier to reason about and faster.
2. **FactFunnelEvents has two dates.** EventDate (when the step happened) is the active relationship; SignupDate is a second, inactive relationship. The funnel measures switch to SignupDate so a March sign-up who pays in April still counts in March's funnel.

Full table and relationship list: [docs/data_model.md](docs/data_model.md).

## Step 3 · Generate the data (`scripts/generate_data.py`)

The data is synthetic and the README says so. The script (pandas and numpy, seed 314):

1. Creates 9,000 trial sign-ups between January 2024 and June 2025, growing over time, each with a province, age band, platform and channel.
2. Walks each through the funnel: about 80% complete onboarding; the chance of a first workout depends on platform; about 55% of those activate (3+ workouts in week one).
3. Decides who pays after the 14-day trial. Activation is the big driver (55% for activated users against 6-22% for others), with a channel effect on top (referrals best, paid social worst).
4. Gives payers a plan (45% Monthly Basic, 35% Monthly Plus, 20% Annual Plus) and, month by month, a chance to cancel: 7% a month, lower for activated users, annual plans and referrals, higher for Android.
5. Writes weekly activity rows for weeks with any use, with activity fading in the weeks before a customer cancels.

## Step 4 · Load and shape the data in Power Query (`powerquery/`)

* **`DataFolder` parameter:** every query reads `DataFolder & "file.csv"`, so the whole report points to a new folder by changing one value.
* **`DimDate`** is generated in M (no CSV): a list of dates for full calendar years 2024-2025, plus Year, Quarter, MonthName, YearMonth, MonthStart, WeekStart (Monday), IsWeekend and InDataRange. Full years are needed for time intelligence; InDataRange lets every page hide the empty months after June 2025.
* **`DimCustomer`** shows the most common cleaning steps: replace empty strings with real nulls (trial-only customers have no plan or paid date), set types, **merge** the channel table in (a left join), add a "Customer Type" column, and remove columns the model doesn't need.
* **`DimChannel`** has "Enable load" turned off: it only feeds the merge.
* Every query sets column types explicitly, with a culture for numbers and dates, so the report behaves the same on any computer's regional settings.

## Step 5 · Write the measures (`dax/measures.dax`)

The ideas behind them, in the order they appear:

**Filter context and `CALCULATE`.** Every visual cell is a filter (this month, this plan). `CALCULATE` changes that filter for one calculation. Almost every measure here is built on it.

**Semi-additive snapshots** (`Active Subscribers`, `MRR`).
```dax
VAR LastMonth = MAX ( FactSubscriptionMonth[MonthStart] )
RETURN CALCULATE ( SUM ( FactSubscriptionMonth[ActiveEnd] ), REMOVEFILTERS ( DimDate ), DimDate[MonthStart] = LastMonth )
```
Find the last month in the selection, clear the date filter, then sum only that month. Selecting all of 2024 gives the December figure instead of 12 months added together.

**Averages of monthly ratios** (`Monthly Churn Rate`, `Weekly Active Users`). `AVERAGEX ( VALUES ( DimDate[MonthStart] ), ... )` loops over each month in the selection, calculates that month's rate, and averages them. Months with nothing to measure return BLANK and are skipped automatically.

**Time intelligence** (`MRR Previous Month`). `DATEADD ( DimDate[Date], -1, MONTH )` shifts the selection back a month. It only works because DimDate is marked as a date table and has every date with no gaps.

**Inactive relationships** (funnel measures). `USERELATIONSHIP ( FactFunnelEvents[SignupDate], DimDate[Date] )` switches on the dotted relationship for that one calculation.

**Removing one filter but not others** (`Funnel % of Sign-ups`, `Activation Rate`). On the funnel visual each bar is filtered to one step. To divide by sign-ups, the measure removes the step filter (`REMOVEFILTERS ( DimFunnelStep )`) but keeps the date, channel and platform filters.

**Set logic** (`Paid Rate if Activated`). `CALCULATETABLE ( VALUES ( CustomerKey ) ... )` returns lists of customers. `INTERSECT ( Paid, Activated )` is the customers in both lists; `EXCEPT ( SignedUp, Activated )` is sign-ups who never activated. Counting rows of those lists gives the two conversion rates.

**Disconnected table** (`Cohort Retention %`). `MonthsSince` is just the numbers 0-17 with no relationships, used as the matrix columns. The measure reads the column's number with `SELECTEDVALUE`, filters the fact to `MonthsSinceStart = k`, and returns BLANK when the cohort hasn't reached month k yet, so the matrix shows a clean triangle instead of misleading zeros.

## Step 6 · Design the pages (`docs/dashboard_spec.md`)

Design rules used:

* **One question per page**, written at the top of the spec.
* **Cards first, trends second:** the top row says where things stand; the charts below say how they got there.
* **One colour for data**, a second colour only to highlight (for example the weakest channel).
* **Trend charts ignore the month slicer** (Edit interactions), so selecting June changes the cards without collapsing the trend lines to one point.
* **The same header and slicer row on every page**, so users always know what they're looking at.

## Step 7 · Check every KPI independently (`scripts/expected_values.py`)

This is the step that separates a dashboard you can trust from one that only looks right. The script recalculates every measure in pandas using the same definitions, for specific filters (June 2025, the year 2024, Q1 2025 sign-ups, by channel, by plan, the full cohort matrix), and writes [docs/expected_values.md](docs/expected_values.md).

When you build the .pbix, set the same filters and the cards must match. A mismatch points straight to the problem: usually a missing relationship, an active relationship that should be inactive, or an unmarked date table.

## Step 8 · Draw layout previews (`scripts/render_previews.py`)

Power BI Desktop only runs on Windows, so the .pbix couldn't be built here. To show the planned layout, the four pages were drawn with matplotlib from the same numbers. Each image says it is a preview and not a Power BI screenshot. Replace them with real screenshots once the report is built (build guide, step 9).

## Step 9 · What you still need to do

1. Build the .pbix in Power BI Desktop with [docs/build_guide.md](docs/build_guide.md) (about 1-2 hours).
2. Check the cards against [docs/expected_values.md](docs/expected_values.md).
3. Commit the .pbix and real screenshots, and update the README's status note.

---

## How to talk about this project in an interview

> "I designed a star schema with three fact tables at different grains (monthly subscription snapshots, weekly activity and funnel events) and wrote about thirty DAX measures for a subscription KPI dashboard. The interesting parts were handling snapshot measures like MRR so they don't add up across months, reading the funnel by sign-up date with an inactive relationship, and building a cohort matrix with a disconnected table. Before trusting the dashboard I reconciled every KPI against an independent calculation in pandas. The main insight was that trial users who activate in the first week convert at five times the rate of those who don't, so onboarding is the lever."

Questions to be ready for:

* *Why can't you just sum active subscribers?* They're a snapshot; summing months counts the same people again and again.
* *Why an inactive relationship instead of a second date table?* One date table keeps slicers simple; `USERELATIONSHIP` switches the path only where needed.
* *Why average monthly churn instead of total churn over the period?* So a quarter's number is comparable with a month's.
* *How do you know the numbers are right?* An independent recalculation in pandas, written down as expected values.

## Ideas to extend it yourself

1. Add a **churn by plan** chart and a **revenue retention (NRR)** measure.
2. Add **row-level security** so a regional manager only sees their province.
3. Add a **what-if parameter** ("if activation rose 5 points, how much MRR?").
4. Save the report as a **Power BI Project (.pbip)** so the model is stored as readable text in GitHub.
