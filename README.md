# 🌙 Saudi YouTube Activity: Ramadan vs Normal Period

Analysing **behavioural differences** in Saudi Arabic YouTube commenting during Ramadan compared to a normal January control period — entirely **free** using the YouTube Data API v3.

---

## 📁 Project Structure

```
youtube/
├── data/
│   ├── ramadan_comments.csv      ← 1,478 raw comments (Ramadan period)
│   ├── normal_comments.csv       ← 1,891 raw comments (Normal period)
│   ├── processed_comments.csv    ← cleaned + temporal/text features (3,369 rows)
│   ├── engineered_comments.csv  ← final analysis-ready dataset (30 columns)
│   ├── hourly_activity.csv       ← comment counts by hour × period
│   ├── hourly_engagement.csv     ← avg engagement by hour × period
│   └── late_night_stats.csv      ← late-night summary stats
│
├── scripts/
│   ├── collect_data.py           ← YouTube API v3 data collection
│   ├── preprocess.py             ← cleaning + feature extraction
│   ├── feature_engineering.py   ← derived features + aggregations
│   └── analysis.py              ← all visualisations
│
├── visuals/
│   ├── activity_by_hour.png
│   ├── engagement_by_hour.png
│   ├── comment_length_distribution.png
│   ├── weekday_hour_heatmap.png
│   ├── ramadan_vs_normal_activity.png
│   └── late_night_comparison.png
│
└── README.md
```

---

## 🔑 Getting Your Free API Key (5 minutes)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select an existing one)
3. Enable **YouTube Data API v3** (APIs & Services → Library)
4. Create credentials → **API Key** (APIs & Services → Credentials)
5. Copy the key — that's it, no billing required

**Free quota:** 10,000 units/day. This project uses ~800 units per full run.

---

## 🚀 How to Run

```bash
# 1. Install dependencies (one-time)
pip install google-api-python-client pandas matplotlib seaborn numpy

# 2. Collect real YouTube comments
python scripts/collect_data.py --api_key YOUR_YOUTUBE_API_KEY

# 3. Clean and extract features
python scripts/preprocess.py

# 4. Engineer higher-level features
python scripts/feature_engineering.py

# 5. Generate all charts
python scripts/analysis.py
```

---

## 🗂️ Dataset

| Period | Dates collected | Comments | Unique videos |
|--------|----------------|----------|---------------|
| **Ramadan** | Feb 24 – Mar 8, 2026 | 1,478 | 45 |
| **Normal**  | Jan 6 – Jan 20, 2026 | 1,891 | 56 |

> **Note on date ranges:** The collection script uses weekly sub-windows to ensure
> videos are sampled evenly across all days of each period, avoiding recency bias
> where only the most recently published videos would be returned.

**Collection strategy:**
- `search.list` split into 7-day sub-windows per period, with `regionCode=SA` and `relevanceLanguage=ar`, to ensure even weekday coverage
- `videos.list` enriches each video with view/like/comment counts (batches of 50, 1 unit each)
- `commentThreads.list` pulls top-level comments per video ordered by time (1 unit/page of 100)

**Features in the engineered dataset (30 columns):**

| Category | Features |
|----------|----------|
| Raw | `comment_id`, `video_id`, `date`, `content`, `likeCount`, `replyCount`, `author`, `video_title`, `channel_title`, `video_published`, `video_views`, `video_likes` |
| Temporal | `hour_of_day`, `day_of_week`, `day_num`, `is_weekend`, `is_late_night` |
| Text | `comment_length_chars`, `word_count`, `emoji_count`, `hashtag_count`, `arabic_char_count`, `is_arabic` |
| Engagement | `engagement_score`, `engagement_tier` |
| Derived | `time_block`, `has_emoji`, `has_hashtag`, `is_long_comment`, `period` |

---

## 📊 Key Findings

| Metric | Ramadan | Normal |
|--------|---------|--------|
| Total comments | 1,478 | 1,891 |
| Peak comment hour | **1:00 AM** | **10:00 PM** |
| Late-night (11PM–4AM) | **30.3%** | **26.2%** |
| Ramadan uplift | **+4.1 percentage points** | — |
| Avg engagement score | **2.46** | 1.38 |

- Ramadan activity peaks at **1 AM** vs 10 PM for the normal period — a full 3-hour shift
- **35.7%** of Ramadan comments fall in the Late Night block (23:00–05:00) vs 30.8% normally
- The **Evening block (18–22h) shrinks by 7.6pp** during Ramadan — users are offline at Iftar and Tarawih
- Average engagement per comment is **78% higher** during Ramadan (2.46 vs 1.38)

---

## 🛠️ Dependencies

```
google-api-python-client
pandas
matplotlib
seaborn
numpy
```
