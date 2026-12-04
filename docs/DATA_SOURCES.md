# Data sources — how to get your Instagram data

`igrowth` only works with **your own data**, the **official API**, or **public data you collect by hand**. It never scrapes Instagram.

| Source | Reach / saves / shares | Effort | Best for |
|---|---|---|---|
| A. Official API (`igrowth fetch`) | ✅ | Medium (one-time token) | Regular, automated analysis |
| B. Meta Business Suite / Professional Dashboard export | ✅ | Low | One-off deep analysis |
| C. "Download your information" (JSON) | ❌ (captions, dates, formats only) | Low | Cadence & caption analysis, personal accounts |
| D. Manual CSV | whatever you type | High | Small accounts, competitors (public numbers only) |

## A. Official Instagram API
Requirements: an Instagram **Professional** account (Business or Creator).

1. Go to developers.facebook.com → *My Apps* → create an app → add the **Instagram** product.
2. Choose **Instagram API with Instagram Login** (simplest; no Facebook Page needed).
3. Add your Instagram account as a tester, then generate a token with the permissions `instagram_business_basic` and `instagram_business_manage_insights`.
4. Put it in `.env` / your shell (never commit it):
   ```bash
   # macOS/Linux
   export IG_ACCESS_TOKEN="..."
   # Windows PowerShell
   $env:IG_ACCESS_TOKEN = "..."
   ```
5. Fetch and analyze:
   ```bash
   python -m igrowth fetch --out data --limit 150
   python -m igrowth analyze --posts data/posts.json --profile data/profile.json --lang en --tz Europe/Istanbul
   ```
Using **Facebook Login** instead (account linked to a Facebook Page): pass `--host graph.facebook.com --user-id <IG user id>` and use a token with `instagram_basic`, `instagram_manage_insights`, `pages_read_engagement`.

Notes
- Tokens expire (short-lived ≈ 1 hour, long-lived ≈ 60 days). Refresh them in the Meta developer dashboard.
- Metric names change between API versions; `fetch` skips metrics your version does not support. Use `--api-version` to pin a version.
- Run `fetch` weekly: each run appends today's follower count to `data/profile.json → follower_history`, which powers the growth analysis.

## B. Meta Business Suite / Professional Dashboard export
1. business.facebook.com → **Insights** → **Content** (or *Professional dashboard → Insights → Content you shared*).
2. Pick Instagram, select a period of **90 days or more**, all post types.
3. **Export data** → CSV. Pass the file directly:
   ```bash
   python -m igrowth analyze --posts "Export.csv" --followers 12400 --lang tr --tz Europe/Istanbul
   ```
Column names are recognized in English, Turkish, Spanish, Portuguese, French, German, Italian, Indonesian and Russian. If a column is not recognized, rename the header to one of: `id, timestamp, media_type, caption, likes, comments, saves, shares, reach, views, follows, profile_visits, duration, avg_watch, url`.
Excel files: save as **CSV UTF-8** first.

## C. Instagram "Download your information"
Instagram app → Settings → *Accounts Center* → *Your information and permissions* → *Download your information* → select your account → **Format: JSON** → date range → create files.
Unzip and pass the folder:
```bash
python -m igrowth analyze --posts ./instagram-yourname-2026-12-01 --followers 3200
```
This export has no reach/like counts, so you get cadence, formats, caption length, hashtags, CTA and language analysis — not engagement rates.

## D. Manual CSV
```bash
python -m igrowth template --out data
```
Fill `data/posts_template.csv` (one row per post) and `data/profile_template.json`. Only `timestamp` plus at least one metric are needed; leave unknown cells empty.

For competitors use `competitors_template.csv` with **publicly visible** numbers only (likes, comments, views). Results are follower-based, so treat them as rough.
