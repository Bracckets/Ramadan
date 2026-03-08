# 🌙 Saudi YouTube Activity: Ramadan vs Normal Period

I Analyzed **behavioural differences** in Saudi Arabic YouTube commenting during Ramadan
compared to a normal January control period — entirely **free** using the YouTube Data API v3.

---

## 📁 Project Structure

```
saudi-youtube-ramadan-analysis/
├── data/
│   ├── ramadan_comments.csv      ← raw comments (Ramadan period)
│   ├── normal_comments.csv       ← raw comments (Normal period)
│   ├── processed_comments.csv    ← cleaned + temporal/text features
│   └── engineered_comments.csv  ← final analysis-ready dataset
│
├── scripts/
│   ├── collect_data.py           ← YouTube API v3 data collection
│   ├── preprocess.py             ← cleaning + feature extraction
│   ├── feature_engineering.py   ← derived features + aggregations
│   └── analysis.py              ← all 6 visualisations
│
├── visuals/
│   ├── activity_by_hour.png
│   ├── engagement_by_hour.png
│   ├── comment_length_distribution.png
│   ├── weekday_hour_heatmap.png
│   ├── ramadan_vs_normal_activity.png
│   └── late_night_comparison.png
│
├── notebook/
│   └── analysis.ipynb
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

## 🗂️ Dataset Description

| Period | Dates | Source |
|--------|-------|--------|
| **Ramadan** | Feb 18 – Mar 8, 2026 | Saudi Arabic YouTube videos |
| **Normal**  | Jan 1 – Jan 20, 2026 | Saudi Arabic YouTube videos |

**Collection strategy:**
- `search.list` with `regionCode=SA`, `relevanceLanguage=ar` → find Saudi videos
- `videos.list` → enrich with view/like/comment counts (batch of 50, 1 unit)
- `commentThreads.list` → pull top-level comments per video (1 unit/page)

**Features extracted:**
`hour_of_day`, `day_of_week`, `is_weekend`, `is_late_night`,
`comment_length_chars`, `word_count`, `emoji_count`, `hashtag_count`,
`arabic_char_count`, `engagement_score`, `time_block`

---

## 📊 Expected Key Findings

| Metric | Ramadan | Normal |
|--------|---------|--------|
| Peak comment hour | ~1–3 AM | ~9–11 PM |
| Late-night comments (23–04) | Higher % | Lower % |
| Engagement late-night | Higher | Lower |

---

## 🛠️ Dependencies

```
google-api-python-client
pandas
matplotlib
seaborn
numpy
```
