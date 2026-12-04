# Competitor & niche benchmark — learn from public posts, ethically

**Inputs:** 3–5 accounts the user names, and data the user collects **manually** from public posts (or the accounts' own exports if they share them): date, format, likes, comments, views (if public), caption. Use `igrowth template` → `competitors.csv`.

**Language:** answer in the user's language; quote captions in original language.

## Steps
1. Run `igrowth analyze --posts competitors/<account>.csv --followers <public count> --format json --out reports/competitor-<account>` for each account (basis will be follower-based ER or interactions — weaker than reach-based, say so).
2. Compare with the user's own `analysis.json`: posting frequency, format mix, median interactions per 1k followers, caption length, hashtag habits, recurring series, hook patterns.
3. Find **gaps**: topics/formats competitors do that work and the user doesn't; and **white space**: what nobody in the set covers well.
4. Turn findings into 5 content ideas that fit the user's voice (never copy).

## Output
Comparison table, 3 lessons, 5 original ideas, 1 positioning sentence ("the only account that … for …").

## Rules
- Do **not** scrape Instagram, log in as other users, or use unofficial APIs; this violates Instagram's terms. Only public, manually collected or official data.
- Do not copy captions, visuals or audio; take patterns, not content.
