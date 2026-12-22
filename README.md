# Subscription KPI Dashboard in Power BI

**A four-page Power BI dashboard for a subscription app: revenue, acquisition funnel, engagement and cohort retention.**

This repository holds the complete build kit: a star-schema dataset, Power Query (M) scripts, 29 DAX measures, a page-by-page layout spec, a step-by-step build guide, and an independent pandas check of every KPI.

> **About the data:** everything here is **synthetic**. `scripts/generate_data.py` simulates a fictional fitness-app subscription ("Pulsewave") with a fixed seed. No real company or customer data is used.

> **Status:** the dashboard pages below are **layout previews drawn in Python** from the same data, not Power BI screenshots. The `.pbix` is assembled in Power BI Desktop by following [docs/build_guide.md](docs/build_guide.md). The DAX and M were written for Power BI but haven't been run in Power BI yet; [docs/expected_values.md](docs/expected_values.md) lists the numbers each measure must return, so the build can be checked line by line.

---

## The business questions

Pulsewave offers a 14-day free trial, then a monthly or annual plan. Leadership wants one place to answer:

1. **Overview:** how many subscribers and how much recurring revenue do we have, and is it growing?
2. **Acquisition and activation:** how many trial users become payers, and which channels bring the best ones?
3. **Engagement:** are people actually using the app?
4. **Retention:** how long do subscribers stay, and is that improving?

## What the dashboard shows (June 2025)

| KPI | Value |
|---|---|
| Active subscribers | 1,533 (net +111 in June) |
| MRR | $24,323 CAD, +7.7% on May |
| ARPU | $15.87 CAD |
| Monthly churn rate | 4.36% in June; 4.02% average for Jan-Jun 2025 |
| Trial-to-paid rate (all sign-ups) | 22.8% |
| Stickiness (WAU / MAU) | 64.6% |

**Insights**

* **Activation is the biggest lever.** Trial users who complete 3+ workouts in their first week become paying subscribers at 54.2%, against 10.6% for everyone else, yet only 28.1% of sign-ups activate. Onboarding work should aim at that first week.
* **The biggest channel converts worst.** Paid Social brings the most sign-ups (3,059) but converts at 19.3%, against 27.6% for referrals and 26.5% for partner gyms.
* **Usage is deepening.** Stickiness rose from 37% in January 2024 to 65% in June 2025.
* **About two thirds of a cohort is still paying after a year.** The January 2024 cohort kept 66.1% of subscribers at month 12 and 53.6% at month 17. Cohorts are small (56-173 subscribers), so single cells move a lot from month to month.

![Executive overview](images/page1_overview.png)

![Acquisition and activation](images/page2_acquisition.png)

![Engagement](images/page3_engagement.png)

![Retention](images/page4_retention.png)

---

## What's in the repository

| Folder | Contents |
|---|---|
| `data/` | 7 CSV files: 4 dimensions and 3 fact tables (about 105,000 rows) |
| `powerquery/` | one M script per query, plus the `DataFolder` parameter and a calendar table built in M |
| `dax/measures.dax` | every measure, grouped into display folders, with comments |
| `docs/data_model.md` | star schema diagram, relationships and design reasons |
| `docs/dashboard_spec.md` | page-by-page layout: every visual, field and format |
| `docs/build_guide.md` | click-by-click steps to build the .pbix |
| `docs/expected_values.md` | the KPI values the finished dashboard must show, calculated independently in pandas |
| `scripts/` | data generator, the pandas KPI check, and the preview renderer |
| `images/` | page previews |

## Data model

```mermaid
erDiagram
    DimDate ||--o{ FactSubscriptionMonth : "MonthStart"
    DimDate ||--o{ FactActivityWeek : "WeekStart"
    DimDate ||--o{ FactFunnelEvents : "EventDate (active)"
    DimDate ||..o{ FactFunnelEvents : "SignupDate (inactive)"
    DimCustomer ||--o{ FactSubscriptionMonth : "CustomerKey"
    DimCustomer ||--o{ FactActivityWeek : "CustomerKey"
    DimCustomer ||--o{ FactFunnelEvents : "CustomerKey"
    DimPlan ||--o{ FactSubscriptionMonth : "PlanKey"
    DimFunnelStep ||--o{ FactFunnelEvents : "StepKey"
```

## DAX highlights

| Technique | Measure |
|---|---|
| Semi-additive snapshot (last month in context) | `Active Subscribers`, `MRR` |
| Average of monthly ratios with `AVERAGEX` | `Monthly Churn Rate`, `Weekly Active Users` |
| Time intelligence with `DATEADD` | `MRR Previous Month`, `MRR MoM %` |
| Inactive relationship with `USERELATIONSHIP` | funnel measures (read by sign-up date) |
| Set logic with `INTERSECT` and `EXCEPT` | `Paid Rate if Activated`, `Paid Rate if Not Activated` |
| Disconnected table and `SELECTEDVALUE` | `Cohort Retention %` |
| `RELATED` across a relationship | `Churned MRR` |

Example, the cohort retention measure:

```dax
Cohort Retention % =
VAR k = SELECTEDVALUE ( MonthsSince[MonthsSinceStart] )
VAR Cohort = SELECTEDVALUE ( DimCustomer[CohortMonth] )
VAR LastDataMonth = CALCULATE ( MAX ( FactSubscriptionMonth[MonthStart] ), REMOVEFILTERS () )
RETURN
    IF (
        NOT ISBLANK ( Cohort ) && EDATE ( Cohort, k ) <= LastDataMonth,
        DIVIDE ( COALESCE ( [Cohort Retained], 0 ), [Cohort Size] )
    )
```

## How to run and build

```bash
pip install pandas numpy matplotlib
python scripts/generate_data.py      # rebuilds data/*.csv (already included)
python scripts/expected_values.py    # recalculates every KPI in pandas -> docs/expected_values.md
python scripts/render_previews.py    # redraws the page previews
```

Then follow [docs/build_guide.md](docs/build_guide.md) in Power BI Desktop and check your cards against [docs/expected_values.md](docs/expected_values.md).

## KPI definitions

| KPI | Definition |
|---|---|
| Active subscribers | paying subscribers at the end of the last month in the selection |
| MRR | monthly recurring revenue at the end of that month; annual plans count as price / 12 |
| ARPU | MRR / active subscribers |
| Monthly churn rate | cancellations in a month / subscribers on the 1st, averaged over the months selected |
| Activation rate | share of trial sign-ups with 3+ workouts in their first 7 days |
| Trial-to-paid rate | share of trial sign-ups who became paying subscribers |
| WAU, MAU | distinct users with any activity in a week or month (averaged over the selection) |
| Stickiness | WAU / MAU |
| Cohort retention | share of a first-payment cohort still subscribed k months later |
