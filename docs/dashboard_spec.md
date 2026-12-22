# Dashboard specification: four pages

Canvas 16:9 (1280 × 720). One theme colour for data (blue `#257de0`), orange `#f47230` only to highlight. Every page has the same header: title on the left, the `[Data Through]` measure as a card on the right, and the slicers in one row under the header.

**Page filter on every page:** DimDate[InDataRange] = True.

Layout previews of each page are in `images/` (drawn in Python from the same data; replace with real screenshots once built).

---

## Page 1 · Executive overview

Question it answers: *how is the subscription business doing this month?*

| Area | Visual | Fields |
|---|---|---|
| Slicer | Slicer (dropdown) | DimDate[YearMonth], single select, default 2025-06 |
| Row of 5 cards | Card | `[Active Subscribers]`, `[MRR]`, `[ARPU]`, `[Monthly Churn Rate]`, `[ARR]` |
| Card subtitles | Card reference labels (or text boxes with measures) | `[Net New Subscribers]`, `[MRR MoM %]`, `[Churned Subscribers]` |
| Left chart | Line chart | X: DimDate[MonthStart] (continuous, edit interactions so the month slicer does **not** filter it); Y: `[MRR]` |
| Right chart | Clustered column chart | X: DimDate[MonthStart]; Y: `[New Subscribers]`, `[Churned Subscribers]` (slicer interaction off) |
| Optional | Stacked bar | Y: DimPlan[PlanName]; X: `[MRR]` |

Formats: MRR and ARR as currency, 0 decimals; ARPU currency, 2 decimals; churn rate percentage, 2 decimals.

## Page 2 · Acquisition and activation

Question: *are we turning trial users into payers, and through which channels?*

| Area | Visual | Fields |
|---|---|---|
| Slicers | Slicer | DimDate[Date] (between, labelled "Sign-up date"), DimCustomer[Channel], DimCustomer[Platform] |
| Row of 4 cards | Card | `[Trial Sign-ups]`, `[Activation Rate]`, `[Trial-to-Paid Rate]`, `[Paid Rate if Activated]` (subtitle `[Paid Rate if Not Activated]`) |
| Left chart | Funnel | Category: DimFunnelStep[StepName] (sort by StepOrder); Values: `[Funnel Customers]`; tooltip `[Funnel % of Sign-ups]` |
| Right chart | Clustered bar | Y: DimCustomer[Channel]; X: `[Trial-to-Paid Rate]`, sorted descending |
| Optional | Line chart | X: DimDate[MonthStart]; Y: `[Activation Rate]`, `[Trial-to-Paid Rate]` |

Note: the date slicer on this page filters by sign-up date because every measure here uses `USERELATIONSHIP` on SignupDate.

## Page 3 · Engagement

Question: *are people actually using the app?*

| Area | Visual | Fields |
|---|---|---|
| Slicers | Slicer | DimDate[YearMonth], DimCustomer[Platform], DimCustomer[Customer Type] |
| Row of 4 cards | Card | `[Weekly Active Users]`, `[Monthly Active Users]`, `[Stickiness (WAU/MAU)]`, `[Workouts per Active User-Week]` |
| Left chart | Line chart | X: DimDate[MonthStart]; Y: `[Monthly Active Users]`, `[Weekly Active Users]` (slicer interaction off for the month slicer) |
| Right chart | Line chart | X: DimDate[MonthStart]; Y: `[Stickiness (WAU/MAU)]` |
| Optional | Clustered column | X: DimCustomer[Platform]; Y: `[Workouts per Active User-Week]` |

## Page 4 · Retention

Question: *how long do subscribers stay, and is it improving?*

| Area | Visual | Fields |
|---|---|---|
| Slicers | Slicer | DimPlan[PlanName], DimCustomer[Channel] |
| Left (large) | Matrix | Rows: DimCustomer[CohortMonth] (filter out blank); Columns: MonthsSince[MonthsSinceStart]; Values: `[Cohort Retention %]`. Conditional formatting > Background colour > gradient, light blue (low) to dark blue (high). Turn off row and column totals. |
| Right | Line chart | X: DimDate[MonthStart]; Y: `[Monthly Churn Rate]` |
| Optional | Card | `[Churned MRR]` |

## Interactions and polish checklist

* Format > Edit interactions: month slicers should not filter the trend charts on pages 1 and 3.
* Sort DimFunnelStep[StepName] by StepOrder (Column tools > Sort by column).
* Sort DimDate[MonthName] by MonthNumber.
* Hide key columns (CustomerKey, PlanKey, StepKey) and raw flag columns from report view.
* Put every measure in a `_Measures` table with display folders matching `dax/measures.dax`.
* Add alt text to each visual (Format > General > Alt text) for accessibility.
