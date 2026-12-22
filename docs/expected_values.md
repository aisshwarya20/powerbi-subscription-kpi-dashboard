# Expected values for checking the Power BI build

Produced by `scripts/expected_values.py`, which recalculates each measure in pandas with the same definition as `dax/measures.dax`. Set the filter shown, and the Power BI card or visual should match to the cent or the decimal. If one doesn't, the measure or a relationship is wrong.

All data is synthetic.

## 1 · Month slicer = June 2025

| Measure | Expected |
|---|---|
| Active Subscribers | 1,533 |
| Subscribers at Start | 1,422 |
| New Subscribers | 173 |
| Churned Subscribers | 62 |
| Net New Subscribers | 111 |
| Monthly Churn Rate | 4.36% |
| MRR | $24,323.36 |
| ARR | $291,880.32 |
| ARPU | $15.87 |
| MRR Previous Month | $22,575.13 |
| MRR MoM % | 7.74% |
| Churned MRR | $1,011.43 |
| Weekly Active Users | 1,311.4 |
| Monthly Active Users | 2,030 |
| Stickiness (WAU/MAU) | 64.6% |

## 2 · Year slicer = 2024

| Measure | Expected |
|---|---|
| Active Subscribers (end of Dec 2024) | 1,006 |
| MRR (Dec 2024) | $16,082.12 |
| New Subscribers | 1,239 |
| Churned Subscribers | 233 |
| Monthly Churn Rate (average of Feb-Dec; Jan has no subscribers at the start) | 4.09% |

## 3 · Date range = Jan to Jun 2025

| Measure | Expected |
|---|---|
| Active Subscribers (end of Jun) | 1,533 |
| New Subscribers | 817 |
| Churned Subscribers | 290 |
| Monthly Churn Rate | 4.02% |

## 4 · Funnel, all sign-ups (no date filter, or InDataRange = TRUE)

| Step | Funnel Customers | Funnel % of Sign-ups |
|---|---|---|
| Signed up | 9,000 | 100.0% |
| Completed onboarding | 7,264 | 80.7% |
| First workout | 4,672 | 51.9% |
| Activated (3+ workouts in 7 days) | 2,526 | 28.1% |
| Became paid subscriber | 2,056 | 22.8% |

| Measure | Expected |
|---|---|
| Activation Rate | 28.1% |
| Trial-to-Paid Rate | 22.8% |
| Paid Rate if Activated | 54.2% |
| Paid Rate if Not Activated | 10.6% |
| Workouts per Active User-Week | 2.43 |
| Minutes per Active User-Week | 90.7 |

## 5 · Sign-up date = Q1 2025 (tests USERELATIONSHIP)

| Measure | Expected |
|---|---|
| Trial Sign-ups | 1,643 |
| Activation Rate | 28.2% |
| Trial-to-Paid Rate | 22.8% |

## 6 · By acquisition channel, all sign-ups

| Channel | Trial Sign-ups | Activation Rate | Trial-to-Paid Rate |
|---|---|---|---|
| Referral | 1,074 | 28.1% | 27.6% |
| Partner Gyms | 921 | 28.3% | 26.5% |
| Organic | 1,937 | 29.3% | 24.3% |
| Paid Search | 2,009 | 27.7% | 22.7% |
| Paid Social | 3,059 | 27.4% | 19.3% |

## 7 · By plan, June 2025

| Plan | Active Subscribers | MRR |
|---|---|---|
| Annual Plus | 369 | $5,535.00 |
| Monthly Basic | 640 | $8,313.60 |
| Monthly Plus | 524 | $10,474.76 |

## 8 · Cohort Retention % (matrix: CohortMonth × MonthsSinceStart)

A blank means the cohort hasn't reached that month yet.

| Cohort | Size | M1 | M3 | M6 | M9 | M12 | M15 | M17 |
|---|---|---|---|---|---|---|---|---|
| 2024-01 | 56 | 94.6% | 91.1% | 89.3% | 76.8% | 66.1% | 60.7% | 53.6% |
| 2024-02 | 86 | 96.5% | 93.0% | 82.6% | 70.9% | 64.0% | 54.7% |  |
| 2024-03 | 82 | 97.6% | 86.6% | 70.7% | 63.4% | 56.1% | 52.4% |  |
| 2024-04 | 95 | 96.8% | 85.3% | 72.6% | 66.3% | 58.9% |  |  |
| 2024-05 | 110 | 94.5% | 85.5% | 74.5% | 63.6% | 56.4% |  |  |
| 2024-06 | 113 | 93.8% | 85.0% | 78.8% | 67.3% | 60.2% |  |  |
| 2024-07 | 129 | 96.9% | 85.3% | 76.7% | 69.8% |  |  |  |
| 2024-08 | 107 | 95.3% | 87.9% | 78.5% | 74.8% |  |  |  |
| 2024-09 | 118 | 95.8% | 84.7% | 75.4% | 67.8% |  |  |  |
| 2024-10 | 110 | 96.4% | 89.1% | 80.0% |  |  |  |  |
| 2024-11 | 107 | 96.3% | 77.6% | 66.4% |  |  |  |  |
| 2024-12 | 126 | 99.2% | 92.1% | 82.5% |  |  |  |  |
| 2025-01 | 135 | 95.6% | 86.7% |  |  |  |  |  |
| 2025-02 | 120 | 96.7% | 91.7% |  |  |  |  |  |
| 2025-03 | 118 | 97.5% | 89.8% |  |  |  |  |  |
| 2025-04 | 129 | 96.1% |  |  |  |  |  |  |
| 2025-05 | 142 | 95.8% |  |  |  |  |  |  |
| 2025-06 | 173 |  |  |  |  |  |  |  |
