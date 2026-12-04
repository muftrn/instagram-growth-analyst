# AGENTS.md — Instagram Growth Analyst

Instructions for AI coding agents (OpenAI Codex, Google Antigravity "agy", Claude Code, Cursor, Gemini CLI, …).
Claude Code reads this through `CLAUDE.md`; Antigravity/Gemini also through `GEMINI.md`.

## What this repo is
A toolkit that analyzes an Instagram account's content and gives explainable growth advice.
- `igrowth/` — Python package, **standard library only** (Python ≥ 3.10). Deterministic: same input → same numbers.
  - `loaders.py` CSV/JSON/Instagram-export/Graph-API → `Post`, `Profile` (multilingual column aliases)
  - `text.py` caption features: hashtags, hook, CTA (12 languages), language detection
  - `metrics.py` all numbers → `analysis.json`; `benchmarks.json` thresholds
  - `recommend.py` rule engine; every rule cites its evidence in `params`
  - `report.py` Markdown + self-contained HTML (RTL aware)
  - `i18n.py` + `locales/*.json` report languages (en, tr, es, pt, fr, de, it, ar, hi, id, ru)
  - `graph_api.py` optional fetch of the user's **own** data via the official Instagram API
  - `prompts/` agent prompts for qualitative work (audit, hooks, calendar, profile, Reel scripts, competitors)
- `skills/instagram-growth-analyst/SKILL.md` — the canonical agent skill. Mirrored to `.claude/skills/`, `.agents/skills/` (Codex) and `.agent/skills/` (Antigravity) by `python scripts/sync_skills.py`.
- `.agent/workflows/` — Antigravity slash-command workflows.

## When the user asks for an Instagram analysis
Follow `skills/instagram-growth-analyst/SKILL.md` step by step. Short version:
```bash
python -m igrowth analyze --posts <file|folder> --profile <profile.json> --lang <code> --tz <zone> --out reports/<date>
python -m igrowth prompt content-audit   # then follow it using reports/<date>/analysis.json
```

## Commands
| Task | Command |
|---|---|
| Run tests | `python -m unittest discover -s tests -v` |
| Demo report | `python -m igrowth analyze --posts examples/sample_posts.csv --profile examples/sample_profile.json --lang tr --out reports/demo` |
| Regenerate demo data | `python scripts/make_sample.py` |
| Sync skill copies | `python scripts/sync_skills.py` (run after editing `skills/`) |
| List languages / prompts | `python -m igrowth langs` · `python -m igrowth prompt` |

## Conventions
- No third-party runtime dependencies. If you need one, make it optional and keep the stdlib path working.
- Every new metric goes into `analysis.json`; every new rule in `recommend.py` needs `rec.<id>.title` and `rec.<id>.body` in **all** locale files (tests enforce identical keys and placeholders).
- New report language: copy `igrowth/locales/en.json` to `<code>.json`, translate values, keep `{placeholders}` unchanged, add CTA words in `text.py` `CTA_KEYWORDS`.
- New export format: add header aliases to `_ALIASES` in `loaders.py` (lowercase; punctuation is ignored) and a test.
- Keep thresholds in `benchmarks.json`, not in code.
- Edit `skills/…/SKILL.md` only, then run `scripts/sync_skills.py`; tests fail if copies drift.

## Language policy for agents
- Reply to the user in the user's language.
- Content meant for publishing (hooks, captions, scripts, bio) goes in the creator's content language (`profile.language` or dominant `captions.languages`).

## Safety & ethics (non-negotiable)
- Only the user's own data, official APIs, or manually collected public data. Do not build or run scrapers, login automation, or unofficial Instagram APIs.
- Never suggest buying followers/likes, follow/unfollow, engagement pods, spam DMs or mass commenting.
- `data/`, `reports/`, `.env` hold personal data and tokens: never commit them, never print tokens.
