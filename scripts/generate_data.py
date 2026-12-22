"""
Generate the SYNTHETIC star-schema dataset for the Pulsewave dashboard.

Pulsewave is a fictional fitness-app subscription (14-day free trial, then a
monthly or annual plan). Nothing here is real company or customer data.

Writes CSVs to data/:
  DimCustomer.csv            one row per trial sign-up
  DimPlan.csv                subscription plans
  DimChannel.csv             acquisition channels
  DimFunnelStep.csv          onboarding funnel steps, in order
  FactFunnelEvents.csv       one row per customer per funnel step reached
  FactSubscriptionMonth.csv  one row per paying customer per month subscribed
  FactActivityWeek.csv       one row per customer per week with any activity

The calendar table (DimDate) is built in Power Query (powerquery/DimDate.pq).

Usage:  python scripts/generate_data.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 314
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
START, END = pd.Timestamp("2024-01-01"), pd.Timestamp("2025-06-30")
N = 9000
TRIAL_DAYS = 14

CHANNELS = pd.DataFrame({
    "ChannelKey": [1, 2, 3, 4, 5],
    "ChannelName": ["Paid Social", "Paid Search", "Organic", "Referral", "Partner Gyms"],
    "ChannelGroup": ["Paid", "Paid", "Unpaid", "Unpaid", "Partnership"],
})
CH_SHARE = [0.34, 0.22, 0.22, 0.12, 0.10]
CH_CONVERT = {1: 0.85, 2: 1.0, 3: 1.05, 4: 1.25, 5: 1.15}     # trial-to-paid multiplier
CH_CHURN = {1: 1.15, 2: 1.0, 3: 0.95, 4: 0.8, 5: 0.85}         # churn multiplier

PLANS = pd.DataFrame({
    "PlanKey": [1, 2, 3],
    "PlanName": ["Monthly Basic", "Monthly Plus", "Annual Plus"],
    "BillingPeriod": ["Monthly", "Monthly", "Annual"],
    "ListPriceCAD": [12.99, 19.99, 179.99],
    "MonthlyRevenueCAD": [12.99, 19.99, 15.00],     # annual price / 12, used for MRR
})
PLAN_SHARE = [0.45, 0.35, 0.20]
PLAN_CHURN = {1: 1.0, 2: 0.9, 3: 0.3}

STEPS = pd.DataFrame({
    "StepKey": [1, 2, 3, 4, 5],
    "StepName": ["Signed up", "Completed onboarding", "First workout",
                 "Activated (3+ workouts in 7 days)", "Became paid subscriber"],
    "StepOrder": [1, 2, 3, 4, 5],
})


def month_start(ts: pd.Timestamp) -> pd.Timestamp:
    return ts.to_period("M").to_timestamp()


def main() -> None:
    rng = np.random.default_rng(SEED)
    DATA.mkdir(exist_ok=True)

    # ---- customers (trial sign-ups), growing over time ------------------------
    days = (END - START).days + 1
    w = np.linspace(1.0, 1.8, days)
    signup = START + pd.to_timedelta(rng.choice(days, N, p=w / w.sum()), unit="D")
    signup = pd.DatetimeIndex(np.sort(signup.values))
    cust = pd.DataFrame({
        "CustomerKey": np.arange(1, N + 1),
        "SignupDate": signup.date,
        "Province": rng.choice(["Ontario", "Quebec", "British Columbia", "Alberta", "Manitoba", "Nova Scotia"],
                               N, p=[0.40, 0.20, 0.15, 0.12, 0.07, 0.06]),
        "AgeBand": rng.choice(["18-24", "25-34", "35-44", "45-54", "55+"], N, p=[0.18, 0.34, 0.26, 0.14, 0.08]),
        "Platform": rng.choice(["iOS", "Android", "Web"], N, p=[0.45, 0.35, 0.20]),
        "ChannelKey": rng.choice(CHANNELS.ChannelKey, N, p=CH_SHARE),
    })

    # ---- onboarding funnel ---------------------------------------------------
    plat_first = cust.Platform.map({"iOS": 0.70, "Android": 0.62, "Web": 0.55}).to_numpy()
    onboarded = rng.random(N) < 0.80
    first = onboarded & (rng.random(N) < plat_first)
    activated = first & (rng.random(N) < 0.55)
    p_paid = np.where(activated, 0.55, np.where(first, 0.22, 0.06)) * cust.ChannelKey.map(CH_CONVERT).to_numpy()
    paid_start = signup + pd.Timedelta(days=TRIAL_DAYS)
    paid = (rng.random(N) < p_paid) & (paid_start <= END)

    events = []
    for i, c in cust.iterrows():
        s = pd.Timestamp(c.SignupDate)
        reached = [(1, s)]
        if onboarded[i]:
            reached.append((2, s + pd.Timedelta(days=int(rng.integers(0, 2)))))
        if first[i]:
            reached.append((3, s + pd.Timedelta(days=int(rng.integers(0, 4)))))
        if activated[i]:
            reached.append((4, s + pd.Timedelta(days=int(rng.integers(3, 7)))))
        if paid[i]:
            reached.append((5, paid_start[i]))
        for step, d in reached:
            if d <= END:
                events.append((c.CustomerKey, step, d.date(), s.date()))
    ev = pd.DataFrame(events, columns=["CustomerKey", "StepKey", "EventDate", "SignupDate"])

    # ---- subscriptions (monthly snapshot) -------------------------------------
    plan = np.where(paid, rng.choice(PLANS.PlanKey, N, p=PLAN_SHARE), 0)
    cust["PlanKey"] = np.where(paid, plan, pd.NA)
    cust["PaidStartDate"] = np.where(paid, paid_start.date, pd.NaT)
    cust["CohortMonth"] = [month_start(d).date() if p else pd.NaT for d, p in zip(paid_start, paid)]

    hazard = (0.07 * np.where(activated, 0.6, 1.0)
              * pd.Series(plan).map(PLAN_CHURN).fillna(1).to_numpy()
              * cust.ChannelKey.map(CH_CHURN).to_numpy()
              * cust.Platform.map({"iOS": 0.95, "Android": 1.15, "Web": 1.0}).to_numpy())
    last_month = month_start(END)
    mrr_map = PLANS.set_index("PlanKey").MonthlyRevenueCAD.to_dict()

    rows, end_date = [], {}
    for i in np.flatnonzero(paid):
        m = month_start(paid_start[i])
        k = 0
        while m <= last_month:
            is_new = k == 0
            churned = (not is_new) and rng.random() < hazard[i]
            active_end = not churned
            rows.append((m.date(), cust.CustomerKey[i], int(plan[i]), int(not is_new), int(is_new),
                         int(churned), int(active_end), k,
                         round(mrr_map[int(plan[i])] if active_end else 0.0, 2)))
            if churned:
                end_date[i] = m + pd.Timedelta(days=int(rng.integers(0, 28)))
                break
            m = (m + pd.offsets.MonthBegin(1))
            k += 1
    sub = pd.DataFrame(rows, columns=["MonthStart", "CustomerKey", "PlanKey", "ActiveStart", "IsNew",
                                      "IsChurned", "ActiveEnd", "MonthsSinceStart", "MRR_CAD"])

    # ---- weekly activity -------------------------------------------------------
    act = []
    for i in range(N):
        s = signup[i]
        stop = end_date.get(i, END if paid[i] else s + pd.Timedelta(days=TRIAL_DAYS))
        stop = min(stop, END)
        week = s - pd.Timedelta(days=s.weekday())                  # Monday of sign-up week
        lam = 3.0 if activated[i] else (1.3 if first[i] else 0.4)
        p_active = 0.85 if activated[i] else (0.6 if first[i] else 0.25)
        n = 0
        while week <= stop:
            decay = 0.6 if (i in end_date and (end_date[i] - week).days < 35) else 1.0   # fades before churn
            if rng.random() < p_active * decay:
                workouts = rng.poisson(lam * decay)
                sessions = workouts + rng.poisson(1.0) + 1
                minutes = int(workouts * rng.normal(32, 6) + sessions * 3)
                act.append((week.date(), cust.CustomerKey[i], sessions, workouts, max(minutes, 2)))
            week += pd.Timedelta(days=7)
            n += 1
    activity = pd.DataFrame(act, columns=["WeekStart", "CustomerKey", "Sessions", "Workouts", "ActiveMinutes"])

    # ---- write -------------------------------------------------------------------
    cust["PlanKey"] = cust.PlanKey.astype("Int64")
    cust.to_csv(DATA / "DimCustomer.csv", index=False)
    PLANS.to_csv(DATA / "DimPlan.csv", index=False)
    CHANNELS.to_csv(DATA / "DimChannel.csv", index=False)
    STEPS.to_csv(DATA / "DimFunnelStep.csv", index=False)
    ev.to_csv(DATA / "FactFunnelEvents.csv", index=False)
    sub.to_csv(DATA / "FactSubscriptionMonth.csv", index=False)
    activity.to_csv(DATA / "FactActivityWeek.csv", index=False)
    for f in sorted(DATA.glob("*.csv")):
        print(f"{f.name:28s} {sum(1 for _ in open(f)) - 1:>8,d} rows")


if __name__ == "__main__":
    main()
