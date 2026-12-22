"""
Recalculate the dashboard's KPIs in pandas, using exactly the same
definitions as dax/measures.dax, and write docs/expected_values.md.

Use it to check your Power BI build: set the same filters in Power BI and
the cards should show these numbers. Reconciling a dashboard against an
independent calculation is how you prove the DAX is right.

Also writes results/*.csv used by scripts/render_previews.py.

Usage:  python scripts/expected_values.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)

sub = pd.read_csv(D / "FactSubscriptionMonth.csv", parse_dates=["MonthStart"])
ev = pd.read_csv(D / "FactFunnelEvents.csv", parse_dates=["EventDate", "SignupDate"])
act = pd.read_csv(D / "FactActivityWeek.csv", parse_dates=["WeekStart"])
cust = pd.read_csv(D / "DimCustomer.csv", parse_dates=["SignupDate", "CohortMonth"])
plan = pd.read_csv(D / "DimPlan.csv")
chan = pd.read_csv(D / "DimChannel.csv")
steps = pd.read_csv(D / "DimFunnelStep.csv")
cust = cust.merge(chan, on="ChannelKey")


def months(start, end):
    return pd.date_range(start, end, freq="MS")


def snapshot(period_months):
    s = sub[sub.MonthStart.isin(period_months)]
    last, first = s.MonthStart.max(), s.MonthStart.min()
    active = int(sub.loc[sub.MonthStart == last, "ActiveEnd"].sum())
    mrr = float(sub.loc[sub.MonthStart == last, "MRR_CAD"].sum())
    rates = []
    for m in period_months:
        sm = sub[sub.MonthStart == m]
        if sm.ActiveStart.sum() > 0:
            rates.append(sm.IsChurned.sum() / sm.ActiveStart.sum())
    churned = s[s.IsChurned == 1].merge(plan, on="PlanKey")
    return {
        "Active Subscribers": active,
        "Subscribers at Start": int(sub.loc[sub.MonthStart == first, "ActiveStart"].sum()),
        "New Subscribers": int(s.IsNew.sum()),
        "Churned Subscribers": int(s.IsChurned.sum()),
        "Net New Subscribers": int(s.IsNew.sum() - s.IsChurned.sum()),
        "Monthly Churn Rate": sum(rates) / len(rates) if rates else None,   # BLANK in DAX
        "MRR": round(mrr, 2),
        "ARR": round(mrr * 12, 2),
        "ARPU": round(mrr / active, 2),
        "Churned MRR": round(float(churned.MonthlyRevenueCAD.sum()), 2),
    }


def funnel(cust_filter=None, signup_from=None, signup_to=None):
    e = ev.copy()
    if signup_from is not None:
        e = e[(e.SignupDate >= signup_from) & (e.SignupDate <= signup_to)]
    if cust_filter is not None:
        e = e[e.CustomerKey.isin(cust_filter)]
    by_step = e.groupby("StepKey").CustomerKey.apply(set)
    signed, activated, paid = by_step.get(1, set()), by_step.get(4, set()), by_step.get(5, set())
    not_act = signed - activated
    return {
        "counts": {int(k): len(v) for k, v in by_step.items()},
        "Trial Sign-ups": len(signed),
        "Activation Rate": len(activated) / len(signed),
        "Trial-to-Paid Rate": len(paid) / len(signed),
        "Paid Rate if Activated": len(paid & activated) / len(activated),
        "Paid Rate if Not Activated": len(paid & not_act) / len(not_act),
    }


def engagement(month):
    weeks = [w for w in pd.date_range(month, month + pd.offsets.MonthEnd(0), freq="W-MON")]
    wau = [act.loc[act.WeekStart == w, "CustomerKey"].nunique() for w in weeks]
    wau = sum(x for x in wau if x) / len([x for x in wau if x])
    mau = act.loc[act.WeekStart.dt.to_period("M") == month.to_period("M"), "CustomerKey"].nunique()
    return {"Weekly Active Users": round(wau, 1), "Monthly Active Users": mau,
            "Stickiness (WAU/MAU)": wau / mau}


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def money(x):
    return f"${x:,.2f}"


jun25 = snapshot(months("2025-06-01", "2025-06-01"))
may25 = snapshot(months("2025-05-01", "2025-05-01"))
jun25["MRR MoM %"] = (jun25["MRR"] - may25["MRR"]) / may25["MRR"]
y2024 = snapshot(months("2024-01-01", "2024-12-01"))
h1_25 = snapshot(months("2025-01-01", "2025-06-01"))
f_all = funnel()
f_q1 = funnel(signup_from=pd.Timestamp("2025-01-01"), signup_to=pd.Timestamp("2025-03-31"))
eng_jun = engagement(pd.Timestamp("2025-06-01"))
workouts_per_uw = act.Workouts.sum() / len(act)
minutes_per_uw = act.ActiveMinutes.sum() / len(act)

# by channel (all sign-ups)
ch_rows = []
for name, g in cust.groupby("ChannelName"):
    f = funnel(cust_filter=set(g.CustomerKey))
    ch_rows.append({"Channel": name, "Trial Sign-ups": f["Trial Sign-ups"],
                    "Activation Rate": f["Activation Rate"], "Trial-to-Paid Rate": f["Trial-to-Paid Rate"]})
by_channel = pd.DataFrame(ch_rows).sort_values("Trial-to-Paid Rate", ascending=False)

# MRR and subscribers by plan, June 2025
jun = sub[sub.MonthStart == "2025-06-01"].merge(plan, on="PlanKey")
by_plan = jun.groupby("PlanName").agg(active=("ActiveEnd", "sum"), mrr=("MRR_CAD", "sum")).reset_index()

# monthly trend
trend = []
for m in months("2024-01-01", "2025-06-01"):
    s = snapshot([m])
    e = engagement(m)
    trend.append({"Month": m.strftime("%Y-%m"), "Active Subscribers": s["Active Subscribers"],
                  "MRR": s["MRR"], "New": s["New Subscribers"], "Churned": s["Churned Subscribers"],
                  "Churn Rate": None if s["Subscribers at Start"] == 0 else s["Churned Subscribers"] / s["Subscribers at Start"],
                  "WAU": e["Weekly Active Users"], "MAU": e["Monthly Active Users"]})
trend = pd.DataFrame(trend)
trend.to_csv(OUT / "monthly_trend.csv", index=False)

# sign-ups and trial-to-paid by sign-up month
sm = []
for m in months("2024-01-01", "2025-06-01"):
    f = funnel(signup_from=m, signup_to=m + pd.offsets.MonthEnd(0))
    sm.append({"Month": m.strftime("%Y-%m"), "Sign-ups": f["Trial Sign-ups"],
               "Activation Rate": f["Activation Rate"], "Trial-to-Paid Rate": f["Trial-to-Paid Rate"]})
pd.DataFrame(sm).to_csv(OUT / "signup_month_funnel.csv", index=False)

# cohort retention matrix (same rule as [Cohort Retention %])
last = sub.MonthStart.max()
cohorts = sorted(cust.CohortMonth.dropna().unique())
mat = {}
for c in cohorts:
    c = pd.Timestamp(c)
    members = set(cust.loc[cust.CohortMonth == c, "CustomerKey"])
    s = sub[sub.CustomerKey.isin(members)]
    size = s.IsNew.sum()
    row = {}
    for k in range(18):
        if c + pd.DateOffset(months=k) <= last:
            row[k] = s.loc[s.MonthsSinceStart == k, "ActiveEnd"].sum() / size
    mat[c.strftime("%Y-%m")] = {"size": int(size), **row}
cohort = pd.DataFrame(mat).T
cohort.to_csv(OUT / "cohort_retention.csv")

# funnel steps table
fs = steps.copy()
fs["Customers"] = fs.StepKey.map(f_all["counts"])
fs["% of sign-ups"] = fs.Customers / f_all["Trial Sign-ups"]
fs.to_csv(OUT / "funnel_all.csv", index=False)

# ------------------------------------------------------------------ markdown
L = []
L.append("# Expected values for checking the Power BI build\n")
L.append("Produced by `scripts/expected_values.py`, which recalculates each measure in pandas with the same definition as `dax/measures.dax`. "
         "Set the filter shown, and the Power BI card or visual should match to the cent or the decimal. If one doesn't, the measure or a relationship is wrong.\n")
L.append("All data is synthetic.\n")

L.append("## 1 · Month slicer = June 2025\n")
L.append("| Measure | Expected |\n|---|---|")
for k, f in [("Active Subscribers", "{:,}"), ("Subscribers at Start", "{:,}"), ("New Subscribers", "{:,}"),
             ("Churned Subscribers", "{:,}"), ("Net New Subscribers", "{:,}")]:
    L.append(f"| {k} | {f.format(jun25[k])} |")
L.append(f"| Monthly Churn Rate | {pct(jun25['Monthly Churn Rate'], 2)} |")
L.append(f"| MRR | {money(jun25['MRR'])} |")
L.append(f"| ARR | {money(jun25['ARR'])} |")
L.append(f"| ARPU | {money(jun25['ARPU'])} |")
L.append(f"| MRR Previous Month | {money(may25['MRR'])} |")
L.append(f"| MRR MoM % | {pct(jun25['MRR MoM %'], 2)} |")
L.append(f"| Churned MRR | {money(jun25['Churned MRR'])} |")
L.append(f"| Weekly Active Users | {eng_jun['Weekly Active Users']:,} |")
L.append(f"| Monthly Active Users | {eng_jun['Monthly Active Users']:,} |")
L.append(f"| Stickiness (WAU/MAU) | {pct(eng_jun['Stickiness (WAU/MAU)'])} |\n")

L.append("## 2 · Year slicer = 2024\n")
L.append("| Measure | Expected |\n|---|---|")
L.append(f"| Active Subscribers (end of Dec 2024) | {y2024['Active Subscribers']:,} |")
L.append(f"| MRR (Dec 2024) | {money(y2024['MRR'])} |")
L.append(f"| New Subscribers | {y2024['New Subscribers']:,} |")
L.append(f"| Churned Subscribers | {y2024['Churned Subscribers']:,} |")
L.append(f"| Monthly Churn Rate (average of Feb-Dec; Jan has no subscribers at the start) | {pct(y2024['Monthly Churn Rate'], 2)} |\n")

L.append("## 3 · Date range = Jan to Jun 2025\n")
L.append("| Measure | Expected |\n|---|---|")
L.append(f"| Active Subscribers (end of Jun) | {h1_25['Active Subscribers']:,} |")
L.append(f"| New Subscribers | {h1_25['New Subscribers']:,} |")
L.append(f"| Churned Subscribers | {h1_25['Churned Subscribers']:,} |")
L.append(f"| Monthly Churn Rate | {pct(h1_25['Monthly Churn Rate'], 2)} |\n")

L.append("## 4 · Funnel, all sign-ups (no date filter, or InDataRange = TRUE)\n")
L.append("| Step | Funnel Customers | Funnel % of Sign-ups |\n|---|---|---|")
for _, r in fs.iterrows():
    L.append(f"| {r.StepName} | {int(r.Customers):,} | {pct(r['% of sign-ups'])} |")
L.append("")
L.append("| Measure | Expected |\n|---|---|")
for k in ["Activation Rate", "Trial-to-Paid Rate", "Paid Rate if Activated", "Paid Rate if Not Activated"]:
    L.append(f"| {k} | {pct(f_all[k])} |")
L.append(f"| Workouts per Active User-Week | {workouts_per_uw:.2f} |")
L.append(f"| Minutes per Active User-Week | {minutes_per_uw:.1f} |\n")

L.append("## 5 · Sign-up date = Q1 2025 (tests USERELATIONSHIP)\n")
L.append("| Measure | Expected |\n|---|---|")
for k in ["Trial Sign-ups"]:
    L.append(f"| {k} | {f_q1[k]:,} |")
for k in ["Activation Rate", "Trial-to-Paid Rate"]:
    L.append(f"| {k} | {pct(f_q1[k])} |")
L.append("")

L.append("## 6 · By acquisition channel, all sign-ups\n")
L.append("| Channel | Trial Sign-ups | Activation Rate | Trial-to-Paid Rate |\n|---|---|---|---|")
for _, r in by_channel.iterrows():
    L.append(f"| {r.Channel} | {r['Trial Sign-ups']:,} | {pct(r['Activation Rate'])} | {pct(r['Trial-to-Paid Rate'])} |")
L.append("")

L.append("## 7 · By plan, June 2025\n")
L.append("| Plan | Active Subscribers | MRR |\n|---|---|---|")
for _, r in by_plan.iterrows():
    L.append(f"| {r.PlanName} | {int(r.active):,} | {money(r.mrr)} |")
L.append("")

L.append("## 8 · Cohort Retention % (matrix: CohortMonth × MonthsSinceStart)\n")
L.append("A blank means the cohort hasn't reached that month yet.\n")
cols = [1, 3, 6, 9, 12, 15, 17]
L.append("| Cohort | Size | " + " | ".join(f"M{k}" for k in cols) + " |")
L.append("|---|---|" + "|".join("---" for _ in cols) + "|")
for c, r in cohort.iterrows():
    cells = [("" if pd.isna(r.get(k)) else pct(r[k])) for k in cols]
    L.append(f"| {c} | {int(r['size']):,} | " + " | ".join(cells) + " |")
L.append("")
(ROOT / "docs" / "expected_values.md").write_text("\n".join(L))

summary = {"jun25": jun25, "may25_mrr": may25["MRR"], "y2024": y2024, "h1_25": h1_25,
           "funnel_all": {k: v for k, v in f_all.items()}, "funnel_q1_25": f_q1, "eng_jun25": eng_jun,
           "workouts_per_user_week": workouts_per_uw, "minutes_per_user_week": minutes_per_uw,
           "by_channel": by_channel.to_dict("records"),
           "by_plan": by_plan.to_dict("records")}
(OUT / "expected_values.json").write_text(json.dumps(summary, indent=2, default=float))
print((ROOT / "docs" / "expected_values.md").read_text())
