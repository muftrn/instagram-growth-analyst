---
description: Analyze Instagram data and produce a multilingual growth report
---
1. Find the user's data in `data/` (CSV, JSON or an Instagram export folder). If there is none, ask which source they have and point to `docs/DATA_SOURCES.md`; offer `python -m igrowth template --out data`.
2. Ask once, together, for anything missing: follower count, niche, goal, time zone, report language.
3. Run `python -m igrowth analyze --posts <file> --profile data/profile.json --lang <code> --tz <zone> --out reports/<YYYY-MM-DD>`.
4. Read `reports/<date>/analysis.json` and summarise: score, data quality (`summary.basis`), top 3 recommendations with their evidence.
5. Offer next steps: `/ig-audit`, `/ig-hooks`, `/ig-calendar`.
