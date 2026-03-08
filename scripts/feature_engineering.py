"""
feature_engineering.py
-----------------------
Adds higher-level derived features and saves aggregated summary tables.

Usage:
    python scripts/feature_engineering.py
"""

import os
import pandas as pd

PROCESSED  = "data/processed_comments.csv"
ENGINEERED = "data/engineered_comments.csv"


def add_time_blocks(df):
    def _block(h):
        if 6 <= h <= 11:  return "Morning (6–11)"
        if 12 <= h <= 17: return "Afternoon (12–17)"
        if 18 <= h <= 22: return "Evening (18–22)"
        return "Late Night (23–5)"
    df["time_block"] = df["hour_of_day"].apply(_block)
    return df


def add_engagement_tier(df):
    q75 = df["engagement_score"].quantile(0.75)
    q95 = df["engagement_score"].quantile(0.95)
    def _tier(s):
        if s >= q95: return "Viral"
        if s >= q75: return "High"
        if s > 0:    return "Medium"
        return "Low"
    df["engagement_tier"] = df["engagement_score"].apply(_tier)
    return df


def add_flags(df):
    df["has_emoji"]      = df["emoji_count"] > 0
    df["has_hashtag"]    = df["hashtag_count"] > 0
    df["is_long_comment"]= df["comment_length_chars"] > 150
    return df


def run():
    print("Loading processed data …")
    df = pd.read_csv(PROCESSED, encoding="utf-8-sig", parse_dates=["date"])

    df = add_time_blocks(df)
    df = add_engagement_tier(df)
    df = add_flags(df)

    # ── Summary tables ────────────────────────────────────────
    hourly_activity = (
        df.groupby(["period", "hour_of_day"])
        .size().reset_index(name="comment_count")
    )
    hourly_engagement = (
        df.groupby(["period", "hour_of_day"])["engagement_score"]
        .mean().reset_index(name="avg_engagement")
    )
    late_night_stats = (
        df.groupby("period")["is_late_night"]
        .agg(late_night_count="sum", total="count")
        .assign(late_night_pct=lambda x: 100 * x["late_night_count"] / x["total"])
    )

    print("\n── Late-Night Stats ──────────────────────────────────")
    print(late_night_stats.round(1).to_string())

    os.makedirs("data", exist_ok=True)
    df.to_csv(ENGINEERED, index=False, encoding="utf-8-sig")
    hourly_activity.to_csv("data/hourly_activity.csv", index=False)
    hourly_engagement.to_csv("data/hourly_engagement.csv", index=False)
    late_night_stats.to_csv("data/late_night_stats.csv")

    print(f"\n✅  Engineered dataset saved → {ENGINEERED}  shape={df.shape}")
    return df


if __name__ == "__main__":
    run()
