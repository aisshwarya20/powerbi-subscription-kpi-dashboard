# Data model

A star schema: three fact tables at different grains share the same dimensions. All data is synthetic.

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

## Tables

| Table | Grain | Rows | Source |
|---|---|---|---|
| DimDate | one day, 1 Jan 2024 to 31 Dec 2025 | 731 | built in Power Query |
| DimCustomer | one trial sign-up | 9,000 | DimCustomer.csv, with channel merged in from DimChannel.csv |
| DimPlan | one plan | 3 | DimPlan.csv |
| DimFunnelStep | one onboarding step | 5 | DimFunnelStep.csv |
| FactSubscriptionMonth | one paying customer per month subscribed | 14,755 | FactSubscriptionMonth.csv |
| FactFunnelEvents | one customer per funnel step reached | 25,518 | FactFunnelEvents.csv |
| FactActivityWeek | one customer per week with any activity | 55,787 | FactActivityWeek.csv |
| MonthsSince | numbers 0 to 17, not related to anything | 18 | DAX calculated table |

## Relationships (Model view)

| From (many) | To (one) | Cardinality | Filter direction | Active |
|---|---|---|---|---|
| FactSubscriptionMonth[MonthStart] | DimDate[Date] | many-to-one | single | yes |
| FactActivityWeek[WeekStart] | DimDate[Date] | many-to-one | single | yes |
| FactFunnelEvents[EventDate] | DimDate[Date] | many-to-one | single | yes |
| FactFunnelEvents[SignupDate] | DimDate[Date] | many-to-one | single | **no** (used by `USERELATIONSHIP`) |
| FactSubscriptionMonth[CustomerKey] | DimCustomer[CustomerKey] | many-to-one | single | yes |
| FactActivityWeek[CustomerKey] | DimCustomer[CustomerKey] | many-to-one | single | yes |
| FactFunnelEvents[CustomerKey] | DimCustomer[CustomerKey] | many-to-one | single | yes |
| FactSubscriptionMonth[PlanKey] | DimPlan[PlanKey] | many-to-one | single | yes |
| FactFunnelEvents[StepKey] | DimFunnelStep[StepKey] | many-to-one | single | yes |

## Columns worth knowing

**FactSubscriptionMonth**

| Column | Meaning |
|---|---|
| ActiveStart | 1 if subscribed on the 1st of the month |
| IsNew | 1 in the customer's first paid month |
| IsChurned | 1 if they cancelled during the month (never in the first paid month) |
| ActiveEnd | 1 if still subscribed at the end of the month |
| MonthsSinceStart | 0 in the first paid month, 1 the next, and so on |
| MRR_CAD | monthly recurring revenue at month end (annual plans counted as price / 12) |

**DimCustomer:** CohortMonth is the month of first payment (blank for trial-only customers); Customer Type is "Paid" or "Trial only" (added in Power Query).

**DimDate:** MonthStart and WeekStart (Monday) let measures step through months and weeks; InDataRange is TRUE up to 30 June 2025.

## Why it's designed this way

* **Three facts, three grains.** Subscriptions are a monthly snapshot, engagement is weekly, the funnel is event-based. Forcing them into one table would duplicate rows and break sums.
* **Channel merged into DimCustomer.** Keeps the model a clean star (no dimension hanging off another dimension), which is simpler and faster.
* **Inactive SignupDate relationship.** The funnel must be read by sign-up cohort, while other visuals filter events by when they happened. Two relationships to the same date table, one switched on only inside the funnel measures, handles both.
* **Disconnected MonthsSince table.** Gives the cohort matrix its 0-17 columns without filtering any fact directly; the measure reads the selected number with `SELECTEDVALUE`.
