"""
analysis.py
-----------
Generates all publication-quality charts from the engineered dataset.

Charts:
  1. activity_by_hour.png
  2. engagement_by_hour.png
  3. comment_length_distribution.png
  4. weekday_hour_heatmap.png
  5. ramadan_vs_normal_activity.png
  6. late_night_comparison.png

Usage:
    python scripts/analysis.py
"""

import os
import warnings
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings("ignore")
matplotlib.rcParams["figure.dpi"] = 150

PALETTE    = {"ramadan": "#2ECC71", "normal": "#5B8CFF"}
FONT_TITLE = {"fontsize": 15, "fontweight": "bold", "color": "#1a1a2e"}
FONT_LABEL = {"fontsize": 11, "color": "#333333"}
BG         = "#FAFAFA"
GRID       = "#E0E0E0"
VISUALS    = "visuals"

DAY_ORDER = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]


# ── Shared helpers ────────────────────────────────────────────────────────────

def _style(ax, title, xlabel="", ylabel=""):
    ax.set_facecolor(BG)
    ax.figure.patch.set_facecolor("white")
    ax.set_title(title, **FONT_TITLE, pad=14)
    ax.set_xlabel(xlabel, **FONT_LABEL, labelpad=8)
    ax.set_ylabel(ylabel, **FONT_LABEL, labelpad=8)
    ax.tick_params(labelsize=9, colors="#555555")
    ax.grid(axis="y", color=GRID, linewidth=0.7, zorder=0)
    ax.spines[["top","right"]].set_visible(False)
    ax.spines[["left","bottom"]].set_color("#CCCCCC")


def _legend(ax, **kw):
    leg = ax.legend(frameon=True, framealpha=0.85, edgecolor="#DDD",
                    fontsize=9, **kw)
    leg.get_frame().set_linewidth(0.8)


def _save(fig, name):
    path = os.path.join(VISUALS, name)
    fig.savefig(path, bbox_inches="tight", dpi=150)
    plt.close(fig)
    print(f"  💾  {path}")


# ── 1. Activity by hour ───────────────────────────────────────────────────────

def plot_activity_by_hour(df):
    totals = df.groupby("period").size()
    hourly = df.groupby(["period","hour_of_day"]).size().reset_index(name="n")
    hourly["pct"] = hourly.apply(lambda r: 100*r["n"]/totals[r["period"]], axis=1)

    fig, ax = plt.subplots(figsize=(12, 5))
    for period, grp in hourly.groupby("period"):
        grp = grp.sort_values("hour_of_day")
        ax.plot(grp["hour_of_day"], grp["pct"],
                label=period.capitalize(), color=PALETTE[period],
                linewidth=2.5, marker="o", markersize=5, zorder=3)
        ax.fill_between(grp["hour_of_day"], grp["pct"],
                        alpha=0.10, color=PALETTE[period])

    # shade late-night band
    for span in [(23, 24), (0, 4)]:
        ax.axvspan(*span, alpha=0.06, color="#FFB800", zorder=0)
    ax.text(23.1, ax.get_ylim()[1]*0.93, "Late Night",
            fontsize=7.5, color="#9A7200", ha="left")

    ax.set_xticks(range(24))
    _style(ax,
           title="YouTube Comment Activity by Hour\n(Ramadan vs Normal — Saudi Arabia Time UTC+3)",
           xlabel="Hour of Day", ylabel="% of Period's Comments")
    _legend(ax, loc="upper left", title="Period")
    _save(fig, "activity_by_hour.png")


# ── 2. Engagement by hour ─────────────────────────────────────────────────────

def plot_engagement_by_hour(df):
    eng = (df.groupby(["period","hour_of_day"])["engagement_score"]
             .mean().reset_index(name="avg_eng"))

    fig, ax = plt.subplots(figsize=(12, 5))
    for period, grp in eng.groupby("period"):
        grp = grp.sort_values("hour_of_day")
        ax.plot(grp["hour_of_day"], grp["avg_eng"],
                label=period.capitalize(), color=PALETTE[period],
                linewidth=2.5, marker="s", markersize=5)

    ax.set_xticks(range(24))
    _style(ax,
           title="Average Comment Engagement by Hour\n(Ramadan vs Normal — Saudi Arabia Time UTC+3)",
           xlabel="Hour of Day", ylabel="Avg Engagement (Likes + Replies)")
    _legend(ax, loc="upper left", title="Period")
    _save(fig, "engagement_by_hour.png")


# ── 3. Comment length distribution ───────────────────────────────────────────

def plot_comment_length(df):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    fig.patch.set_facecolor("white")

    for period, grp in df.groupby("period"):
        ax1.hist(grp["comment_length_chars"].clip(upper=400),
                 bins=40, alpha=0.55, density=True,
                 color=PALETTE[period], label=period.capitalize())

    _style(ax1, title="Comment Length Distribution",
           xlabel="Characters (capped at 400)", ylabel="Density")
    ax1.legend(fontsize=9)

    plot_df = df[["period","comment_length_chars"]].copy()
    plot_df["Period"] = plot_df["period"].str.capitalize()
    sns.boxplot(data=plot_df, x="Period", y="comment_length_chars",
                palette={k.capitalize(): v for k,v in PALETTE.items()},
                width=0.45, linewidth=1.5,
                flierprops=dict(marker="o", markersize=2, alpha=0.3),
                ax=ax2)
    _style(ax2, title="Comment Length (Box Plot)",
           xlabel="Period", ylabel="Characters")
    ax2.set_ylim(0, 500)

    fig.suptitle("Comment Length: Ramadan vs Normal", **FONT_TITLE, y=1.02)
    _save(fig, "comment_length_distribution.png")


# ── 4. Weekday × Hour heatmap ─────────────────────────────────────────────────

def _heatmap(ax, subset, title, cmap):
    pivot = (subset.groupby(["day_of_week","hour_of_day"])
                   .size().unstack(fill_value=0)
                   .reindex(DAY_ORDER, fill_value=0)
                   .reindex(columns=range(24), fill_value=0))
    sns.heatmap(pivot, ax=ax, cmap=cmap, linewidths=0.3,
                linecolor="#EEE", cbar_kws={"shrink": 0.7, "label": "Comments"})
    ax.set_title(title, **FONT_TITLE, pad=10)
    ax.set_xlabel("Hour of Day", **FONT_LABEL)
    ax.set_ylabel("", **FONT_LABEL)
    ax.set_xticklabels(range(24), rotation=0, fontsize=7)
    ax.tick_params(labelsize=8)


def plot_heatmap(df):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 5))
    fig.patch.set_facecolor("white")
    _heatmap(ax1, df[df["period"]=="ramadan"],
             "Ramadan — Activity Heatmap\n(Weekday × Hour)", "Greens")
    _heatmap(ax2, df[df["period"]=="normal"],
             "Normal — Activity Heatmap\n(Weekday × Hour)", "Blues")
    fig.suptitle("When Do Saudi Users Comment?\n(UTC+3)",
                 **FONT_TITLE, y=1.03)
    _save(fig, "weekday_hour_heatmap.png")


# ── 5. Ramadan vs Normal time-block bar chart ─────────────────────────────────

BLOCK_ORDER = ["Morning (6–11)","Afternoon (12–17)","Evening (18–22)","Late Night (23–5)"]

def plot_time_block_comparison(df):
    totals = df.groupby("period").size()
    counts = df.groupby(["period","time_block"]).size().reset_index(name="n")
    counts["pct"] = counts.apply(lambda r: 100*r["n"]/totals[r["period"]], axis=1)
    pivot = (counts.pivot(index="time_block", columns="period", values="pct")
                   .reindex(BLOCK_ORDER))

    fig, ax = plt.subplots(figsize=(10, 6))
    x, w = np.arange(len(BLOCK_ORDER)), 0.35

    for i, (period, offset) in enumerate([("ramadan", -w/2), ("normal", w/2)]):
        vals = pivot.get(period, pd.Series([0]*len(BLOCK_ORDER))).values
        bars = ax.bar(x + offset, vals, w,
                      label=period.capitalize(), color=PALETTE[period],
                      edgecolor="white", linewidth=0.8)
        for b in bars:
            h = b.get_height()
            if h > 0.8:
                ax.text(b.get_x()+b.get_width()/2, h+0.3,
                        f"{h:.1f}%", ha="center", va="bottom",
                        fontsize=8, color="#333")

    ax.set_xticks(x)
    ax.set_xticklabels(BLOCK_ORDER, fontsize=9)
    _style(ax,
           title="Comment Distribution by Time Block\n(Ramadan vs Normal)",
           xlabel="Time Block", ylabel="% of Period's Comments")
    _legend(ax, loc="upper right")
    _save(fig, "ramadan_vs_normal_activity.png")


# ── 6. Late-night summary card ────────────────────────────────────────────────

def plot_late_night_card(df):
    ln = df.groupby("period")["is_late_night"].agg(["sum","count"])
    ln["pct"] = 100 * ln["sum"] / ln["count"]

    r_pct = ln.loc["ramadan","pct"] if "ramadan" in ln.index else 0
    n_pct = ln.loc["normal", "pct"] if "normal"  in ln.index else 0
    delta = r_pct - n_pct

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    fig.patch.set_facecolor("white")

    items = [
        (f"{r_pct:.1f}%", "Late-Night\nRamadan",  PALETTE["ramadan"]),
        (f"{n_pct:.1f}%", "Late-Night\nNormal",   PALETTE["normal"]),
        (f"{delta:+.1f}%","Ramadan Uplift\n(pct pts)",
         "#E74C3C" if delta >= 0 else "#3498DB"),
    ]
    for ax, (val, label, color) in zip(axes, items):
        ax.set_facecolor(BG)
        ax.text(0.5, 0.58, val, transform=ax.transAxes,
                ha="center", va="center",
                fontsize=40, fontweight="bold", color=color)
        ax.text(0.5, 0.22, label, transform=ax.transAxes,
                ha="center", va="center",
                fontsize=11, color="#555", multialignment="center")
        ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")

    axes[0].set_title("11 PM – 4 AM Activity", **FONT_TITLE, pad=6)
    fig.suptitle("Late-Night YouTube Commenting: Ramadan vs Normal",
                 fontsize=14, fontweight="bold", color="#1a1a2e", y=1.04)
    _save(fig, "late_night_comparison.png")


# ── Summary printout ──────────────────────────────────────────────────────────

def print_summary(df):
    print("\n" + "="*60)
    print("KEY FINDINGS")
    print("="*60)
    for period in ["ramadan", "normal"]:
        sub = df[df["period"]==period]
        if sub.empty: continue
        peak = sub.groupby("hour_of_day").size().idxmax()
        print(f"\n  [{period.upper()}]  n={len(sub):,}")
        print(f"    Peak hour:        {peak:02d}:00 Saudi time")
        print(f"    Late-night %:     {100*sub['is_late_night'].mean():.1f}%")
        print(f"    Avg comment len:  {sub['comment_length_chars'].mean():.0f} chars")
        print(f"    Avg engagement:   {sub['engagement_score'].mean():.2f}")
    print("="*60)


# ── Main ──────────────────────────────────────────────────────────────────────

def run():
    src = "data/engineered_comments.csv"
    if not os.path.exists(src):
        src = "data/processed_comments.csv"

    print(f"Loading {src} …")
    df = pd.read_csv(src, encoding="utf-8-sig", parse_dates=["date"])

    if "time_block" not in df.columns:
        def _b(h):
            if 6<=h<=11: return "Morning (6–11)"
            if 12<=h<=17: return "Afternoon (12–17)"
            if 18<=h<=22: return "Evening (18–22)"
            return "Late Night (23–5)"
        df["time_block"] = df["hour_of_day"].apply(_b)

    os.makedirs(VISUALS, exist_ok=True)
    print("\nGenerating charts …")

    plot_activity_by_hour(df)
    plot_engagement_by_hour(df)
    plot_comment_length(df)
    plot_heatmap(df)
    plot_time_block_comparison(df)
    plot_late_night_card(df)

    print_summary(df)
    print(f"\n✅  All charts saved to ./{VISUALS}/")


if __name__ == "__main__":
    run()
