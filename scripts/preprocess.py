"""
preprocess.py
-------------
Cleans raw YouTube comment CSVs and extracts temporal + textual features.
Timestamps are converted to Saudi Arabia Standard Time (UTC+3).

Usage:
    python scripts/preprocess.py
"""

import re
import os
import pandas as pd

RAW_FILES = {
    "ramadan": "data/ramadan_comments.csv",
    "normal":  "data/normal_comments.csv",
}
PROCESSED = "data/processed_comments.csv"

EMOJI_RE   = re.compile(
    "["
    "\U0001F600-\U0001F64F\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF\U0001F1E0-\U0001F1FF"
    "\U00002700-\U000027BF\U0001F900-\U0001F9FF"
    "\U00002600-\U000026FF"
    "]+", flags=re.UNICODE,
)
HASHTAG_RE = re.compile(r"#\w+")
ARABIC_RE  = re.compile(r"[\u0600-\u06FF]")   # any Arabic character


def load_raw(path: str, period: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Missing: {path}\n"
            f"Run  python scripts/collect_data.py --api_key YOUR_KEY  first."
        )
    df = pd.read_csv(path, encoding="utf-8-sig")
    df["period"] = period
    return df


def clean_dates(df: pd.DataFrame) -> pd.DataFrame:
    # YouTube returns ISO 8601 UTC timestamps e.g. "2026-02-19T01:23:45.000Z"
    df["date"] = pd.to_datetime(df["date"], utc=True, errors="coerce")
    df["date"] = df["date"].dt.tz_convert("Asia/Riyadh")   # → UTC+3
    dropped = df["date"].isna().sum()
    if dropped:
        print(f"  ⚠  Dropped {dropped} rows with unparseable dates")
    df.dropna(subset=["date"], inplace=True)
    return df


def add_temporal_features(df: pd.DataFrame) -> pd.DataFrame:
    df["hour_of_day"] = df["date"].dt.hour
    df["day_of_week"] = df["date"].dt.day_name()
    df["day_num"]     = df["date"].dt.dayofweek   # 0=Mon … 6=Sun
    # Friday + Saturday are the Saudi weekend
    df["is_weekend"]  = df["day_num"].isin([4, 5])
    # Late night: 23:00 – 03:59 local time
    df["is_late_night"] = df["hour_of_day"].apply(lambda h: h >= 23 or h <= 3)
    return df


def add_text_features(df: pd.DataFrame) -> pd.DataFrame:
    text = df["content"].fillna("")
    df["comment_length_chars"] = text.str.len()
    df["word_count"]           = text.str.split().str.len().fillna(0).astype(int)
    df["emoji_count"]          = text.apply(lambda t: len(EMOJI_RE.findall(str(t))))
    df["hashtag_count"]        = text.apply(lambda t: len(HASHTAG_RE.findall(str(t))))
    df["arabic_char_count"]    = text.apply(lambda t: len(ARABIC_RE.findall(str(t))))
    df["is_arabic"]            = df["arabic_char_count"] > 5
    return df


def add_engagement(df: pd.DataFrame) -> pd.DataFrame:
    for col in ["likeCount", "replyCount"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    df["engagement_score"] = df["likeCount"] + df["replyCount"]
    return df


def clean_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df.drop_duplicates(subset="comment_id", inplace=True)
    df = df[df["comment_length_chars"] >= 3].copy()
    print(f"  🧹  Removed {before - len(df)} duplicate/empty rows → {len(df):,} remain")
    return df


def run():
    frames = []
    for period, path in RAW_FILES.items():
        print(f"Loading {period} data from {path} …")
        frames.append(load_raw(path, period))

    df = pd.concat(frames, ignore_index=True)
    print(f"  Combined: {len(df):,} rows")

    df = clean_dates(df)
    df = add_temporal_features(df)
    df = add_text_features(df)
    df = add_engagement(df)
    df = clean_duplicates(df)

    os.makedirs("data", exist_ok=True)
    df.to_csv(PROCESSED, index=False, encoding="utf-8-sig")
    print(f"\n✅  Saved → {PROCESSED}  shape={df.shape}")
    print(f"   Period counts:\n{df['period'].value_counts().to_string()}")
    return df


if __name__ == "__main__":
    run()
