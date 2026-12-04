"""Command line interface: python -m igrowth <command> ..."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from . import __version__
from .i18n import available, normalize, t
from .loaders import load_posts, load_profile
from .metrics import analyze
from .recommend import recommend
from .report import to_html, to_markdown

PKG = Path(__file__).resolve().parent
TEMPLATES = PKG / "templates"
PROMPTS = PKG / "prompts"


def _utf8_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass


def cmd_analyze(a: argparse.Namespace) -> int:
    posts = load_posts(a.posts)
    if not posts:
        print("No posts found in", a.posts, file=sys.stderr)
        return 2
    profile = load_profile(a.profile)
    if a.followers:
        profile.followers = float(a.followers)
    if a.username:
        profile.username = a.username.lstrip("@")
    lang = normalize(a.lang or profile.language or "en")
    res = analyze(posts, profile, tz=a.tz, benchmarks=a.benchmarks)
    recs = recommend(res, lang)
    res["recommendations"] = recs
    res["report_language"] = lang

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    formats = {f.strip() for f in a.format.split(",")}
    written = []
    if "json" in formats:
        (out / "analysis.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), "utf-8")
        written.append(out / "analysis.json")
    if "md" in formats:
        (out / "report.md").write_text(to_markdown(res, recs, lang), "utf-8")
        written.append(out / "report.md")
    if "html" in formats:
        (out / "report.html").write_text(to_html(res, recs, lang), "utf-8")
        written.append(out / "report.html")

    s = res["summary"]
    print(f"{t('report.title', lang)}: {s['posts']} {t('label.posts', lang).lower()}, "
          f"{t('report.score', lang)} {res['score']['total']}/100")
    for r in recs[:5]:
        print(f"  [{t('prio.' + r['priority'], lang)}] {r['title']}")
    for w in written:
        print("  ->", w)
    return 0


def cmd_fetch(a: argparse.Namespace) -> int:
    from .graph_api import GraphError, fetch

    token = a.token or os.environ.get("IG_ACCESS_TOKEN")
    if not token:
        print("Set IG_ACCESS_TOKEN (or pass --token). See docs/DATA_SOURCES.md", file=sys.stderr)
        return 2
    user = a.user_id or os.environ.get("IG_USER_ID", "me")
    try:
        prof, posts = fetch(token, user, a.host, a.api_version, a.limit, not a.no_insights)
    except GraphError as e:
        print("Instagram API error:", e, file=sys.stderr)
        return 1
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pfile = out / "profile.json"
    if pfile.exists():  # keep follower history growing across runs
        old = json.loads(pfile.read_text("utf-8"))
        hist = {h["date"]: h for h in old.get("follower_history", [])}
        for h in prof["follower_history"]:
            hist[h["date"]] = h
        for k in ("niche", "language", "goal", "timezone"):
            if old.get(k):
                prof[k] = old[k]
        prof["follower_history"] = sorted(hist.values(), key=lambda h: h["date"])
    pfile.write_text(json.dumps(prof, ensure_ascii=False, indent=2), "utf-8")
    (out / "posts.json").write_text(json.dumps(posts, ensure_ascii=False, indent=2), "utf-8")
    print(f"@{prof['username']}: {len(posts)} posts -> {out / 'posts.json'}, {pfile}")
    return 0


def cmd_template(a: argparse.Namespace) -> int:
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in TEMPLATES.iterdir():
        dst = out / f.name
        if dst.exists() and not a.force:
            print("exists, skipped:", dst)
            continue
        shutil.copy(f, dst)
        print("->", dst)
    return 0


def cmd_prompt(a: argparse.Namespace) -> int:
    names = sorted(f.stem for f in PROMPTS.glob("*.md"))
    if not a.name:
        for n in names:
            first = (PROMPTS / f"{n}.md").read_text("utf-8").splitlines()[0].lstrip("# ")
            print(f"{n:24} {first}")
        return 0
    match = [n for n in names if n == a.name] or [n for n in names if a.name.lower() in n]
    if not match:
        print("Unknown prompt. Available:", ", ".join(names), file=sys.stderr)
        return 2
    print((PROMPTS / f"{match[0]}.md").read_text("utf-8"))
    return 0


def cmd_langs(_: argparse.Namespace) -> int:
    for code in available():
        print(code, "-", t("lang.name", code))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="igrowth", description="Instagram content & growth analyst")
    p.add_argument("--version", action="version", version=f"igrowth {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    an = sub.add_parser("analyze", help="analyze posts and write a report")
    an.add_argument("--posts", required=True, help="CSV/JSON file or Instagram export folder")
    an.add_argument("--profile", help="profile.json (followers, niche, language, follower_history...)")
    an.add_argument("--followers", type=float, help="current follower count (overrides profile)")
    an.add_argument("--username")
    an.add_argument("--lang", help=f"report language: {', '.join(available())} (default: profile language or en)")
    an.add_argument("--tz", help="time zone for posting-time analysis, e.g. Europe/Istanbul or +03:00")
    an.add_argument("--benchmarks", help="JSON file overriding igrowth/benchmarks.json")
    an.add_argument("--out", default="reports/latest")
    an.add_argument("--format", default="md,html,json", help="comma list of md, html, json")
    an.set_defaults(func=cmd_analyze)

    fe = sub.add_parser("fetch", help="download your own posts + insights via the official Instagram API")
    fe.add_argument("--token", help="access token (default: env IG_ACCESS_TOKEN)")
    fe.add_argument("--user-id", help="IG user id (default: env IG_USER_ID or 'me')")
    fe.add_argument("--host", default="graph.instagram.com", choices=["graph.instagram.com", "graph.facebook.com"])
    fe.add_argument("--api-version", default="v23.0")
    fe.add_argument("--limit", type=int, default=100)
    fe.add_argument("--no-insights", action="store_true")
    fe.add_argument("--out", default="data")
    fe.set_defaults(func=cmd_fetch)

    te = sub.add_parser("template", help="copy blank CSV/JSON templates to fill by hand")
    te.add_argument("--out", default="data")
    te.add_argument("--force", action="store_true")
    te.set_defaults(func=cmd_template)

    pr = sub.add_parser("prompt", help="print an agent prompt (content audit, hooks, calendar...)")
    pr.add_argument("name", nargs="?", help="prompt name; omit to list")
    pr.set_defaults(func=cmd_prompt)

    la = sub.add_parser("langs", help="list report languages")
    la.set_defaults(func=cmd_langs)
    return p


def main(argv: list[str] | None = None) -> int:
    _utf8_stdout()
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError) as e:
        print("Error:", e, file=sys.stderr)
        return 2
