"""
collect_data.py
---------------
Collects YouTube comments from Saudi Arabic videos during two periods:
  • Ramadan   : 2026-02-18 → 2026-03-08
  • Normal    : 2026-01-01 → 2026-01-20

KEY FIX: The period is split into weekly sub-windows before searching.
This forces search.list to return videos spread across ALL days of the
period, instead of piling up on the most recent few days only.

Strategy (quota-efficient):
  Step 1 — search.list per weekly chunk  (100 units/call)
  Step 2 — videos.list in batches of 50  (  1 unit/call)
  Step 3 — commentThreads.list           (  1 unit/call)

Usage:
    pip install google-api-python-client pandas
    python scripts/collect_data.py --api_key YOUR_YOUTUBE_API_KEY
"""

import argparse
import os
import time
import pandas as pd
from datetime import datetime, timedelta, timezone
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────

PERIODS = {
    "ramadan": {
        "publishedAfter":  "2026-02-18T00:00:00Z",
        "publishedBefore": "2026-03-09T00:00:00Z",
        "output":          "data/ramadan_comments.csv",
        "target_comments": 3000,
        "max_videos":      60,
    },
    "normal": {
        "publishedAfter":  "2026-01-01T00:00:00Z",
        "publishedBefore": "2026-01-21T00:00:00Z",
        "output":          "data/normal_comments.csv",
        "target_comments": 3000,
        "max_videos":      60,
    },
}

SEARCH_QUERIES = [
    "السعودية",
    "الرياض",
    "رمضان",
    "برنامج سعودي",
    "vlog سعودي",
]

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def build_youtube(api_key: str):
    return build("youtube", "v3", developerKey=api_key, cache_discovery=False)


def make_weekly_windows(published_after: str, published_before: str) -> list:
    """
    Split the full date range into ~7-day sub-windows.
    This ensures search.list returns videos from every week of the period,
    giving us comments spread across all weekdays — not just the latest days.
    """
    start = datetime.fromisoformat(published_after.replace("Z", "+00:00"))
    end   = datetime.fromisoformat(published_before.replace("Z", "+00:00"))
    windows = []
    cursor = start
    while cursor < end:
        window_end = min(cursor + timedelta(days=7), end)
        windows.append((
            cursor.strftime("%Y-%m-%dT%H:%M:%SZ"),
            window_end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        ))
        cursor = window_end
    return windows


def search_videos(youtube, query: str, published_after: str,
                  published_before: str, max_results: int = 10) -> list:
    """Search for video IDs within a narrow time window."""
    video_ids = []
    page_token = None
    pages_fetched = 0

    while len(video_ids) < max_results and pages_fetched < 2:
        try:
            response = youtube.search().list(
                part="id",
                q=query,
                type="video",
                regionCode="SA",
                relevanceLanguage="ar",
                publishedAfter=published_after,
                publishedBefore=published_before,
                order="date",
                maxResults=min(max_results, 50),
                pageToken=page_token,
                safeSearch="none",
            ).execute()

            for item in response.get("items", []):
                vid = item.get("id", {}).get("videoId")
                if vid:
                    video_ids.append(vid)

            page_token = response.get("nextPageToken")
            pages_fetched += 1
            if not page_token:
                break
            time.sleep(0.5)

        except HttpError as e:
            print(f"    ✗ search error: {e}")
            break

    return video_ids


def enrich_videos(youtube, video_ids: list) -> dict:
    info = {}
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i + 50]
        try:
            resp = youtube.videos().list(
                part="snippet,statistics",
                id=",".join(batch),
                maxResults=50,
            ).execute()

            for item in resp.get("items", []):
                vid   = item["id"]
                snip  = item.get("snippet", {})
                stats = item.get("statistics", {})
                info[vid] = {
                    "video_title":     snip.get("title", ""),
                    "channel_title":   snip.get("channelTitle", ""),
                    "video_published": snip.get("publishedAt", ""),
                    "video_views":     int(stats.get("viewCount",   0) or 0),
                    "video_likes":     int(stats.get("likeCount",   0) or 0),
                    "video_comments":  int(stats.get("commentCount",0) or 0),
                }
        except HttpError as e:
            print(f"    ✗ videos.list error: {e}")
        time.sleep(0.3)

    return info


def get_comments(youtube, video_id: str, max_comments: int = 100) -> list:
    comments  = []
    page_token = None

    while len(comments) < max_comments:
        try:
            response = youtube.commentThreads().list(
                part="snippet",
                videoId=video_id,
                maxResults=100,
                order="time",
                textFormat="plainText",
                pageToken=page_token,
            ).execute()

            for item in response.get("items", []):
                top = item["snippet"]["topLevelComment"]["snippet"]
                comments.append({
                    "comment_id": item["id"],
                    "video_id":   video_id,
                    "date":       top.get("publishedAt", ""),
                    "content":    top.get("textDisplay", ""),
                    "likeCount":  int(top.get("likeCount", 0) or 0),
                    "replyCount": int(item["snippet"].get("totalReplyCount", 0) or 0),
                    "author":     top.get("authorDisplayName", ""),
                })

            page_token = response.get("nextPageToken")
            if not page_token or len(comments) >= max_comments:
                break
            time.sleep(0.3)

        except HttpError as e:
            if e.resp.status == 403:
                break
            print(f"    ✗ commentThreads error (video {video_id}): {e}")
            break

    return comments[:max_comments]


# ─────────────────────────────────────────────
# Main collection loop
# ─────────────────────────────────────────────

def collect_period(youtube, period: str, cfg: dict) -> pd.DataFrame:
    print(f"\n{'='*60}")
    print(f"  Collecting : {period.upper()}")
    print(f"  Window     : {cfg['publishedAfter']} → {cfg['publishedBefore']}")
    print(f"{'='*60}")

    # ── Step 1: Search weekly sub-windows for even day coverage ───
    windows = make_weekly_windows(cfg["publishedAfter"], cfg["publishedBefore"])
    videos_per_window = max(3, cfg["max_videos"] // len(windows))

    print(f"\n  📅 {len(windows)} weekly sub-windows × "
          f"~{videos_per_window} videos each = ~{len(windows)*videos_per_window} target videos")

    all_video_ids = []
    seen_ids: set = set()

    for w_start, w_end in windows:
        print(f"\n  📆 {w_start[:10]} → {w_end[:10]}")
        for query in SEARCH_QUERIES:
            if len(all_video_ids) >= cfg["max_videos"]:
                break
            ids = search_videos(
                youtube, query, w_start, w_end,
                max_results=videos_per_window,
            )
            new = [v for v in ids if v not in seen_ids]
            seen_ids.update(new)
            all_video_ids.extend(new)
            if new:
                print(f"     🔍 '{query[:35]}' → +{len(new)} videos "
                      f"(total: {len(all_video_ids)})")
            time.sleep(1)

        if len(all_video_ids) >= cfg["max_videos"]:
            break

    all_video_ids = all_video_ids[:cfg["max_videos"]]
    print(f"\n  📹 Total unique videos: {len(all_video_ids)}")

    if not all_video_ids:
        print("  ⚠  No videos found — check your API key or quota.")
        return pd.DataFrame()

    # ── Step 2: Enrich with metadata ──────────────────────────────
    print("  📊 Fetching video metadata …")
    video_info = enrich_videos(youtube, all_video_ids)

    videos_with_comments = [
        v for v in all_video_ids
        if video_info.get(v, {}).get("video_comments", 0) > 0
    ]
    print(f"  💬 Videos with comments enabled: {len(videos_with_comments)}")

    # ── Step 3: Collect comments ───────────────────────────────────
    all_comments = []
    comments_per_video = max(
        50, cfg["target_comments"] // max(len(videos_with_comments), 1)
    )

    for i, vid in enumerate(videos_with_comments, 1):
        remaining = cfg["target_comments"] - len(all_comments)
        if remaining <= 0:
            break

        per_vid = min(comments_per_video, remaining, 200)
        meta    = video_info.get(vid, {})
        title   = meta.get("video_title", "")[:50]

        print(f"  [{i:02d}/{len(videos_with_comments)}] {title!r} "
              f"— fetching ≤{per_vid} comments")

        comments = get_comments(youtube, vid, max_comments=per_vid)
        for c in comments:
            c.update({
                "video_title":     meta.get("video_title", ""),
                "channel_title":   meta.get("channel_title", ""),
                "video_published": meta.get("video_published", ""),
                "video_views":     meta.get("video_views", 0),
                "video_likes":     meta.get("video_likes", 0),
            })
        all_comments.extend(comments)
        print(f"       ✓ {len(comments)} comments  "
              f"(running total: {len(all_comments)})")
        time.sleep(0.5)

    df = pd.DataFrame(all_comments)
    df["period"] = period
    print(f"\n  ✅ {len(df)} comments collected for [{period.upper()}]")
    return df


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Collect Saudi YouTube comments via YouTube Data API v3 (free)"
    )
    parser.add_argument("--api_key", required=True,
                        help="YouTube Data API v3 key from Google Cloud Console")
    parser.add_argument("--output_dir", default="data")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    youtube = build_youtube(args.api_key)

    for period, cfg in PERIODS.items():
        df = collect_period(youtube, period, cfg)
        if df.empty:
            print(f"  ⚠  No data for {period} — skipping save")
            continue
        out = os.path.join(args.output_dir, os.path.basename(cfg["output"]))
        df.to_csv(out, index=False, encoding="utf-8-sig")
        print(f"  💾 Saved → {out}  ({len(df):,} rows)")

    print("\n✅  Collection complete. Now run:")
    print("    python scripts/preprocess.py")
    print("    python scripts/feature_engineering.py")
    print("    python scripts/analysis.py")


if __name__ == "__main__":
    main()
