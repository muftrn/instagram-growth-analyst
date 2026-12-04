# Instagram Growth Analyst

**Analyze your Instagram content and get explainable growth advice — in 11 languages, from the terminal or through your AI agent (Claude Code, OpenAI Codex, Google Antigravity).**

🇹🇷 [Türkçe README](README.tr.md)

- 📊 **Deterministic metrics** — engagement rate, save/share/comment rates, reach vs. followers, follows per reach, Reels watch-through, best days & hours, format comparison, caption length, hashtag & keyword lift, CTA usage, posting gaps, trend and follower growth, a 0–100 growth health score.
- 💡 **Explainable recommendations** — 23 rules, each citing the number that triggered it. Thresholds live in [`benchmarks.json`](igrowth/benchmarks.json) and can be overridden per niche.
- 🌍 **Multilingual** — reports in English, Türkçe, Español, Português, Français, Deutsch, Italiano, العربية (RTL), हिन्दी, Bahasa Indonesia, Русский. Captions are analyzed in all of them (language detection, CTA words, hashtags).
- 🤖 **Agent-ready** — one skill + prompt library for Claude Code, Codex and Antigravity; the agent writes hooks, captions, Reel scripts, bios and calendars in the *creator's* language based on the numbers.
- 📦 **Zero dependencies** — Python ≥ 3.10 standard library. Your data never leaves your machine (except when you call the official API yourself).

## Easiest way (no commands)
1. Install [Python 3.10+](https://www.python.org/downloads/) (Windows: tick **"Add python.exe to PATH"**).
2. [Download the ZIP](https://github.com/muftrn/instagram-growth-analyst/archive/refs/heads/main.zip) and unzip it.
3. Double-click **`start.bat`** (Windows, English) / **`baslat.bat`** (Windows, Turkish) / **`start.sh`** (macOS/Linux).
4. Pick *Try with sample data*, or *Analyze my data* and drag your exported CSV into the window. The report opens in your browser.

## Quick start (terminal)
```bash
git clone https://github.com/muftrn/instagram-growth-analyst.git
cd instagram-growth-analyst
python -m igrowth analyze --posts examples/sample_posts.csv --profile examples/sample_profile.json --lang en --out reports/demo
```
Open `reports/demo/report.html`. Then try your own data — see **[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)** (official API, Meta Business Suite CSV, Instagram data download, or manual CSV).

Install as a command (optional): `pip install .` → `igrowth analyze ...`

## Commands
| Command | What it does |
|---|---|
| `igrowth analyze --posts FILE\|FOLDER [--profile p.json] [--followers N] [--lang tr] [--tz Europe/Istanbul] [--out DIR] [--format md,html,json] [--benchmarks my.json]` | Analyze and write `report.md`, `report.html`, `analysis.json` |
| `igrowth fetch [--out data] [--limit 100] [--host graph.instagram.com\|graph.facebook.com]` | Download your own posts + insights through the official API (`IG_ACCESS_TOKEN`) |
| `igrowth template [--out data]` | Blank CSV/JSON templates |
| `igrowth prompt [name]` | List / print agent prompts |
| `igrowth langs` | Report languages |

(Without installing, use `python -m igrowth ...`.)

## Using it with AI agents
| Agent | What it reads | How to start |
|---|---|---|
| **Claude Code** | `CLAUDE.md` → `AGENTS.md`, skill in `.claude/skills/` | Open the folder, run `claude`, say *"analyze my Instagram export in data/"* or `/instagram-growth-analyst` |
| **OpenAI Codex** (CLI / IDE) | `AGENTS.md`, skill in `.agents/skills/` | `codex` in the folder → *"analyze data/export.csv and write me a 30-day plan"* |
| **Google Antigravity (agy)** | `AGENTS.md`/`GEMINI.md`, `.agent/rules/`, `.agent/skills/`, `.agent/workflows/` | Open the folder, use `/ig-analyze`, `/ig-audit`, `/ig-hooks`, `/ig-calendar` |
| Others (Cursor, Gemini CLI, Copilot…) | `AGENTS.md` | Ask the same way |

Use the skill outside this repo: copy `skills/instagram-growth-analyst` into `~/.claude/skills/`, `~/.codex/skills/` (or `~/.agents/skills/`) or Antigravity's global skills folder, and `pip install git+https://github.com/muftrn/instagram-growth-analyst.git` so `igrowth` is on PATH.

### Prompt library (`igrowth prompt <name>`)
`content-audit` · `hooks-captions` · `content-calendar` · `profile-optimization` · `reel-scripts` · `competitor-benchmark`

## How it works
```
CSV / JSON / IG export / Graph API
        │  loaders.py  (multilingual column aliases, number & date parsing)
        ▼
   Post, Profile ──► metrics.py ──► analysis.json ──► recommend.py ──► report.py (md/html, 11 languages)
                         ▲                 │
                    text.py               └──► AI agent + prompts/ → hooks, captions, scripts, calendar
```
- **Performance metric**: engagement rate by *reach* when ≥ 60% of posts have reach; otherwise by followers; otherwise raw interactions or views. The report states which one was used.
- Groups with fewer than 3 posts are ignored; trend compares the first and second half of the period.

## Add a language
1. Copy `igrowth/locales/en.json` → `igrowth/locales/<code>.json` and translate the values (keep `{placeholders}`).
2. Add call-to-action words to `CTA_KEYWORDS` in `igrowth/text.py`.
3. `python -m unittest discover -s tests` — the tests check that every locale has every key and placeholder.

## Ethics
Own data, official APIs, or manually collected public numbers only. No scraping, no bought followers, no follow/unfollow or engagement pods. Benchmarks are heuristics, not guarantees.

## License
MIT
