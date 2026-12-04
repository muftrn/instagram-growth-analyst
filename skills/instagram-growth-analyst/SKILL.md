---
name: instagram-growth-analyst
description: Analyze an Instagram account's posts (CSV/JSON exports, Instagram data download, or the official Graph API) and give evidence-based growth advice — engagement, saves/shares, reach, posting times, formats, hashtags, captions, hooks, profile, content calendar and Reel scripts — in any language. Use when the user wants to analyze Instagram content, grow followers, improve engagement/reach, audit a profile, plan Instagram content, or write hooks/captions/Reel scripts from their own data.
---

# Instagram Growth Analyst

Numbers come from the deterministic `igrowth` CLI; you add the judgment and the creative work. Never invent metrics.

## 0. Setup (once)
- Inside this repo: `python -m igrowth ...` works with no install (Python ≥ 3.10, stdlib only).
- Anywhere else: `pip install git+<this repo URL>` then use `igrowth ...`.
- Windows: if `--tz Europe/Istanbul` fails, `pip install tzdata` or pass `--tz +03:00`.

## 1. Get data (ask only for what is missing)
Accept whatever the user has, in this order of usefulness:
1. **Official API** (own Professional account): `igrowth fetch --out data` with `IG_ACCESS_TOKEN` (and `IG_USER_ID` for Facebook-login tokens). Running it weekly grows `follower_history`.
2. **Meta Business Suite / Professional Dashboard CSV export** — pass the file directly; column names are matched in many languages.
3. **Instagram "Download your information" (JSON)** — pass the folder; it has no reach/likes, so only cadence, format and caption analysis.
4. **Manual CSV** — `igrowth template --out data` creates `posts_template.csv`, `profile_template.json`.
Also ask (once, all together) for: follower count, niche, goal, time zone, content language — or put them in `profile.json`.

Read `docs/DATA_SOURCES.md` when the user needs step-by-step export or token instructions.

## 2. Run the analysis
```bash
python -m igrowth analyze --posts data/posts.csv --profile data/profile.json \
  --lang <report language> --tz <IANA zone or +HH:MM> --out reports/<date>
```
Outputs `report.md`, `report.html` (send this to the user) and `analysis.json` (read this yourself).
`--lang` supports: `python -m igrowth langs` (en, tr, es, pt, fr, de, it, ar, hi, id, ru). For any other language, generate the report in `en` and translate the content of your answer yourself.

## 3. Interpret (read analysis.json, not just the report)
- Check `summary.basis`: `reach` (best) > `followers` > `engagement`/`views` (no rates). Say what it means for reliability.
- Lead with `score`, then the top `recommendations` (each has `params` = the evidence).
- Use `llm_context` (top/bottom captions & hooks) for qualitative patterns the CLI cannot see.
- Ignore groups with < 3 posts; call small samples hypotheses.

## 4. Go deeper with the prompt library
Print a prompt with `python -m igrowth prompt <name>` and follow it:
| Need | Prompt |
|---|---|
| Diagnosis, strengths/bottlenecks, 30-day plan | `content-audit` |
| Hooks, captions, hashtags in the creator's language | `hooks-captions` |
| 4-week calendar | `content-calendar` |
| Bio, pinned posts, highlights | `profile-optimization` |
| Reel scripts | `reel-scripts` |
| Competitor/niche comparison (manual public data) | `competitor-benchmark` |

## 5. Language policy
- Talk to the user in **their** language.
- Anything the creator will publish (hooks, captions, scripts, bio) goes in the **creator's content language**: `profile.language`, else the top entry of `captions.languages`. Keep local norms (formality, hashtag habits, script direction for Arabic).

## 6. Hard rules
- Only the user's own data, official APIs or manually collected public data. No scraping, no logging into other accounts, no unofficial APIs.
- Never recommend bought followers/likes, follow-unfollow, engagement pods, or automation against Instagram's terms.
- No guarantees ("you will get 10k followers"). Give expected direction + how to measure.
- Do not commit `data/` or `reports/` (personal data); they are git-ignored.
