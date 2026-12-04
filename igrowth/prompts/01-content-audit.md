# Content audit — turn the numbers into a diagnosis

**Inputs:** `analysis.json` from `igrowth analyze` (required), the account's niche and goal (from `profile`), optionally screenshots or links the user shares.

**Language:** answer in the user's language. Quote captions in their original language.

## Steps
1. Read `summary`, `score`, `recommendations`, `formats`, `timing`, `captions`, `hashtags`, `keywords`, `top_posts`, `bottom_posts`, `outliers`, `trend`, `growth` and `llm_context`.
2. State the data quality first: number of posts, period, `summary.basis` (reach-based ER is the most reliable; follower-based ER is a weaker proxy; `views`/`engagement` means no rates). If `low_data` is present, frame everything as hypotheses.
3. Compare `llm_context.top_captions` with `llm_context.bottom_captions` qualitatively. Look for differences in: topic, promise/benefit, hook type (question, number, bold claim, story, how-to), specificity, emotional tone, format, length, CTA, language.
4. Name the account's **3 strengths** and **3 bottlenecks**, each tied to a number from the JSON (cite the field, e.g. `formats.CAROUSEL.median_save_rate = 2.3`).
5. Map the bottleneck to the funnel: *discovery* (reach, reach ratio, shares) → *interest* (watch-through, ER) → *conversion* (follow rate, profile visits) → *loyalty* (saves, comments, consistency).
6. Prioritise: what single change is most likely to move the user's goal in the next 30 days?

## Output
- **Verdict** (2–3 sentences, plain language)
- **Strengths** / **Bottlenecks** (bullets with evidence)
- **Top 3 actions for the next 30 days** — each with *what*, *why (evidence)*, *how to measure*
- **Experiments** — 2 A/B-style tests (one variable each, ≥ 6 posts per variant)
- **What not to worry about** (noise in small groups, vanity metrics)

## Rules
- Never invent numbers. If a metric is missing (`null`), say it is missing and how to get it (see docs/DATA_SOURCES.md).
- Correlation ≠ causation; small groups (< 3 posts) are noise.
- No follow/unfollow, engagement pods, bought followers or automation that breaks Instagram's terms.
