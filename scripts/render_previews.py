"""
Draw layout previews of the four dashboard pages with matplotlib, from the
numbers in results/ (written by expected_values.py).

These are PREVIEWS of the planned layout so the README has visuals. They
are not Power BI screenshots: replace them with real screenshots once the
.pbix is built (see docs/build_guide.md, step 9).

Usage:  python scripts/render_previews.py
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
RES, IMG = ROOT / "results", ROOT / "images"
IMG.mkdir(exist_ok=True)

TEXT, MUTED, GRID, PANEL, BG = "#191919", "#666666", "#e6e6e6", "#ffffff", "#f4f5f7"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
plt.rcParams.update({"font.size": 9, "text.color": TEXT, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID,
                     "axes.spines.top": False, "axes.spines.right": False})

ev = json.loads((RES / "expected_values.json").read_text())
trend = pd.read_csv(RES / "monthly_trend.csv")
signups = pd.read_csv(RES / "signup_month_funnel.csv")
funnel = pd.read_csv(RES / "funnel_all.csv")
cohort = pd.read_csv(RES / "cohort_retention.csv", index_col=0)
labels = [pd.Timestamp(m + "-01").strftime("%b %y") for m in trend.Month]


def page(title, subtitle):
    fig = plt.figure(figsize=(13.33, 7.5), dpi=110, facecolor=BG)
    fig.text(0.02, 0.955, title, fontsize=17, weight="bold", color=TEXT)
    fig.text(0.02, 0.925, subtitle, fontsize=9.5, color=MUTED)
    fig.text(0.98, 0.955, "Pulsewave (fictional) · synthetic data", fontsize=9, color=MUTED, ha="right")
    fig.text(0.98, 0.015, "Layout preview drawn in Python from the same data. Not a Power BI screenshot.",
             fontsize=8, color=MUTED, ha="right", style="italic")
    return fig


def card(fig, x, y, w, h, label, value, note=""):
    ax = fig.add_axes([x, y, w, h])
    ax.set_axis_off()
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.04",
                                transform=ax.transAxes, facecolor=PANEL, edgecolor=GRID))
    ax.text(0.07, 0.72, label, fontsize=9, color=MUTED, transform=ax.transAxes)
    ax.text(0.07, 0.30, value, fontsize=20, weight="bold", color=TEXT, transform=ax.transAxes)
    if note:
        ax.text(0.07, 0.09, note, fontsize=8, color=MUTED, transform=ax.transAxes)


def panel(fig, rect, title):
    bg = fig.add_axes(rect)
    bg.set_axis_off()
    bg.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.02",
                                transform=bg.transAxes, facecolor=PANEL, edgecolor=GRID))
    x, y, w, h = rect
    fig.text(x + 0.012, y + h - 0.035, title, fontsize=10.5, weight="bold", color=TEXT)
    ax = fig.add_axes([x + 0.045, y + 0.06, w - 0.065, h - 0.13])
    ax.grid(axis="y", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    return ax


def every_other(ax, n):
    ax.set_xticks(range(n), [l if i % 3 == 0 else "" for i, l in enumerate(labels[:n])], fontsize=8)


# ---------------------------------------------------------------- 1 overview
j = ev["jun25"]
fig = page("Executive overview", "Slicer: June 2025 · cards show the selected month, charts show Jan 2024 to Jun 2025")
cw, gap = 0.18, 0.012
for i, (lab, val, note) in enumerate([
        ("Active subscribers", f"{j['Active Subscribers']:,}", f"Net new +{j['Net New Subscribers']} this month"),
        ("MRR (CAD)", f"${j['MRR']:,.0f}", f"{100 * j['MRR MoM %']:+.1f}% vs May"),
        ("ARPU (CAD)", f"${j['ARPU']:.2f}", "MRR / active subscribers"),
        ("Monthly churn rate", f"{100 * j['Monthly Churn Rate']:.2f}%", f"{j['Churned Subscribers']} cancellations"),
        ("ARR (CAD)", f"${j['ARR'] / 1000:,.0f}K", "MRR x 12")]):
    card(fig, 0.02 + i * (cw + gap + 0.0045), 0.76, cw, 0.13, lab, val, note)
ax = panel(fig, [0.02, 0.06, 0.47, 0.67], "MRR by month (CAD)")
ax.plot(range(len(trend)), trend.MRR, color=BLUE, lw=2)
ax.fill_between(range(len(trend)), trend.MRR, color=BLUE, alpha=0.08)
ax.text(len(trend) - 1, trend.MRR.iloc[-1] + 600, f"${trend.MRR.iloc[-1]:,.0f}", ha="right", fontsize=9)
every_other(ax, len(trend))
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v / 1000:.0f}K"))
ax = panel(fig, [0.505, 0.06, 0.475, 0.67], "New vs cancelled subscribers by month")
x = np.arange(len(trend))
ax.bar(x - 0.2, trend.New, 0.38, color=BLUE, label="New")
ax.bar(x + 0.2, trend.Churned, 0.38, color=ORANGE, label="Cancelled")
ax.legend(frameon=False, loc="upper left", fontsize=8)
every_other(ax, len(trend))
fig.savefig(IMG / "page1_overview.png", facecolor=BG)
plt.close(fig)

# ---------------------------------------------------------------- 2 acquisition
f = ev["funnel_all"]
fig = page("Acquisition and activation", "All sign-ups, Jan 2024 to Jun 2025 · funnel read by sign-up date")
for i, (lab, val, note) in enumerate([
        ("Trial sign-ups", f"{f['Trial Sign-ups']:,}", "18 months"),
        ("Activation rate", f"{100 * f['Activation Rate']:.1f}%", "3+ workouts in first 7 days"),
        ("Trial-to-paid rate", f"{100 * f['Trial-to-Paid Rate']:.1f}%", "became a paying subscriber"),
        ("Paid rate if activated", f"{100 * f['Paid Rate if Activated']:.1f}%", f"vs {100 * f['Paid Rate if Not Activated']:.1f}% if not")]):
    card(fig, 0.02 + i * 0.243, 0.76, 0.232, 0.13, lab, val, note)
ax = panel(fig, [0.02, 0.06, 0.47, 0.67], "Onboarding funnel (% of sign-ups)")
ax.set_position([0.135, 0.12, 0.34, 0.54])   # room for the step names
ax.grid(False)
y = np.arange(len(funnel))[::-1]
ax.barh(y, funnel.Customers, color=BLUE, height=0.62)
for yi, (_, r) in zip(y, funnel.iterrows()):
    ax.text(r.Customers + 120, yi, f"{r.Customers:,}  ({100 * r['% of sign-ups']:.1f}%)", va="center", fontsize=8.5)
ax.set_yticks(y, [s.replace(" (3+ workouts in 7 days)", "") for s in funnel.StepName], fontsize=8.5)
ax.set_xlim(0, 12000)
ax.set_xticks([])
ax.spines["bottom"].set_visible(False)
ax = panel(fig, [0.505, 0.06, 0.475, 0.67], "Trial-to-paid rate by channel")
ax.set_position([0.585, 0.12, 0.38, 0.54])
bc = pd.DataFrame(ev["by_channel"]).sort_values("Trial-to-Paid Rate")
ax.barh(bc.Channel, 100 * bc["Trial-to-Paid Rate"], color=[ORANGE if c == "Paid Social" else BLUE for c in bc.Channel], height=0.6)
for i, v in enumerate(bc["Trial-to-Paid Rate"]):
    ax.text(100 * v + 0.4, i, f"{100 * v:.1f}%", va="center", fontsize=8.5)
ax.grid(axis="x", color=GRID)
ax.grid(axis="y", visible=False)
ax.set_xlim(0, 32)
fig.savefig(IMG / "page2_acquisition.png", facecolor=BG)
plt.close(fig)

# ---------------------------------------------------------------- 3 engagement
e = ev["eng_jun25"]
fig = page("Engagement", "Cards: June 2025 · charts: Jan 2024 to Jun 2025 (trial and paying users)")
for i, (lab, val, note) in enumerate([
        ("Weekly active users", f"{e['Weekly Active Users']:,.0f}", "average per week"),
        ("Monthly active users", f"{e['Monthly Active Users']:,}", "distinct users in the month"),
        ("Stickiness (WAU/MAU)", f"{100 * e['Stickiness (WAU/MAU)']:.1f}%", "share of monthly users active each week"),
        ("Workouts per active user-week", f"{ev['workouts_per_user_week']:.2f}", f"{ev['minutes_per_user_week']:.0f} active minutes")]):
    card(fig, 0.02 + i * 0.243, 0.76, 0.232, 0.13, lab, val, note)
ax = panel(fig, [0.02, 0.06, 0.47, 0.67], "Weekly and monthly active users")
ax.plot(range(len(trend)), trend.MAU, color=BLUE, lw=2, label="Monthly active users")
ax.plot(range(len(trend)), trend.WAU, color=AQUA, lw=2, label="Weekly active users (avg)")
ax.legend(frameon=False, loc="upper left", fontsize=8)
every_other(ax, len(trend))
ax = panel(fig, [0.505, 0.06, 0.475, 0.67], "Stickiness (WAU / MAU) by month")
st = 100 * trend.WAU / trend.MAU
ax.plot(range(len(trend)), st, color=BLUE, lw=2, marker="o", ms=3)
ax.set_ylim(0, 100)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
every_other(ax, len(trend))
fig.savefig(IMG / "page3_engagement.png", facecolor=BG)
plt.close(fig)

# ---------------------------------------------------------------- 4 retention
fig = page("Retention", "Cohort = month of first payment · matrix value = % of the cohort still subscribed k months later")
ax = panel(fig, [0.02, 0.06, 0.6, 0.83], "Cohort retention matrix")
ax.grid(False)
ks = [str(k) for k in range(0, 18)]
m = cohort[ks].to_numpy(dtype=float) * 100
cmap = LinearSegmentedColormap.from_list("blue", ["#e8f1fc", "#9cc3f2", BLUE, "#0f4f99"])
cmap.set_bad(PANEL)
ax.imshow(np.ma.masked_invalid(m), cmap=cmap, vmin=40, vmax=100, aspect="auto")
for i in range(m.shape[0]):
    for k in range(m.shape[1]):
        if not np.isnan(m[i, k]):
            ax.text(k, i, f"{m[i, k]:.0f}", ha="center", va="center", fontsize=6.5,
                    color="white" if m[i, k] > 75 else TEXT)
ax.set_xticks(range(18), ks, fontsize=7.5)
ax.set_yticks(range(len(cohort)), [pd.Timestamp(c + "-01").strftime("%b %y") for c in cohort.index], fontsize=7.5)
ax.set_xlabel("Months since first payment")
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax = panel(fig, [0.635, 0.06, 0.345, 0.83], "Monthly churn rate")
cr = 100 * trend["Churn Rate"]
ax.plot(range(len(trend)), cr, color=ORANGE, lw=2, marker="o", ms=3)
ax.set_ylim(0, 8)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
every_other(ax, len(trend))
fig.savefig(IMG / "page4_retention.png", facecolor=BG)
plt.close(fig)
print("Previews written to images/")
