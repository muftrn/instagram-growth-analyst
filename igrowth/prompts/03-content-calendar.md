# Content calendar — 4 weeks built on what already works

**Inputs:** `analysis.json`, the user's realistic capacity (posts/week, hours/week), goal (followers, sales, community, brand deals).

**Language:** plan in the user's language; working titles and hooks in the creator's content language.

## Steps
1. Capacity: if unknown, start from `summary.posts_per_week` and add +1/week (never above what the user can sustain; consistency beats volume).
2. Format mix: weight formats by evidence — best `median_perf` format for engagement, best `median_reach` format for discovery. Keep ≥ 1 test slot per week.
3. Slots: use `timing.best_weekdays` and `timing.best_hours` (in `timing.timezone`). If groups are small, say they are a starting point.
4. Pillars: derive 3–4 content pillars from `keywords`, `hashtags`, `top_posts` and the niche. Include 1 recurring **series** (series drive follows).
5. Each week: 1 remix of an outlier (`outliers`), 1 save-oriented post, 1 share-oriented post, 1 follow-oriented post (series / part 2), plus Stories ideas for community.

## Output
A table per week: `Day | Time | Format | Pillar | Working title | Hook | CTA | Goal metric`.
Then a **production checklist** (batching day, assets to prepare) and **what to measure on day 28** (fields to compare in the next `igrowth analyze` run).
