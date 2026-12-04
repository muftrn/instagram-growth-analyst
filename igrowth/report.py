"""Render an analysis + recommendations as Markdown or a self-contained HTML page."""
from __future__ import annotations

import html
from typing import Any

from .i18n import RTL, fmt_num, normalize, t

Block = tuple  # ("p", text) | ("table", headers, rows) | ("recs", recs)


def _sections(res: dict[str, Any], recs: list[dict], lang: str) -> list[tuple[str, list[Block]]]:
    s = res["summary"]
    N = lambda x, d=1: fmt_num(x, lang, d)  # noqa: E731
    P = lambda x, d=2: t("fmt.pct", lang, v=fmt_num(x, lang, d)) if x is not None else "–"  # noqa: E731
    perf_label = t(f"perf.{s['basis']}", lang)
    perf_fmt = (lambda x: P(x)) if s["basis"] in ("reach", "followers") else (lambda x: N(x, 0))
    out: list[tuple[str, list[Block]]] = []

    sc = res["score"]
    score_rows = [[t(f"score.{k}", lang), f"{v}/100"] for k, v in sc["components"].items()]
    out.append((t("report.score", lang) + (f": {sc['total']}/100" if sc["total"] is not None else ""),
                [("table", [t("label.component", lang), t("label.value", lang)], score_rows)]))

    rows = [
        [t("label.posts", lang), N(s["posts"], 0)],
        [t("label.posts_per_week", lang), N(s["posts_per_week"])],
        [t("label.followers", lang), N(s["followers"], 0)],
        [perf_label, perf_fmt(s["median_perf"])],
        [t("label.median_reach", lang), N(s["median_reach"], 0)],
        [t("label.median_views", lang), N(s["median_views"], 0)],
        [t("label.save_rate", lang), P(s["median_save_rate"])],
        [t("label.share_rate", lang), P(s["median_share_rate"])],
        [t("label.follow_rate", lang), P(s["median_follow_rate"], 3)],
        [t("label.reach_ratio", lang), P(s["median_reach_ratio"] * 100 if s["median_reach_ratio"] is not None else None, 0)],
        [t("label.watch_ratio", lang), P(s["median_watch_ratio"] * 100 if s["median_watch_ratio"] is not None else None, 0)],
    ]
    rows = [r for r in rows if r[1] != "–"]
    out.append((t("report.summary", lang), [("table", [t("label.metric", lang), t("label.value", lang)], rows)]))

    out.append((t("report.recommendations", lang), [("recs", recs)] if recs else [("p", t("report.no_recs", lang))]))

    def group_table(groups: dict[str, dict], first_col: str, label: Any = lambda k: k) -> Block:
        hdr = [first_col, t("label.count", lang), perf_label, t("label.median_reach", lang),
               t("label.save_rate", lang), t("label.share_rate", lang)]
        body = [[label(k), N(v["count"], 0), perf_fmt(v["median_perf"]), N(v["median_reach"], 0),
                 P(v["median_save_rate"]), P(v["median_share_rate"])] for k, v in groups.items()]
        return ("table", hdr, body)

    fm = dict(sorted(res["formats"].items(), key=lambda kv: -kv[1]["count"]))
    out.append((t("report.formats", lang), [group_table(fm, t("label.format", lang), lambda k: t(f"fmt.{k}", lang))]))

    tm = res["timing"]
    order = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    wd = {k: tm["weekday"][k] for k in order if k in tm["weekday"]}
    hb = dict(sorted(tm["hour_block"].items()))
    if wd:
        out.append((t("report.timing", lang) + f" ({tm['timezone']})", [
            group_table(wd, t("label.weekday", lang), lambda k: t(f"wd.{k}", lang)),
            group_table(hb, t("label.hours", lang)),
        ]))

    c = res["captions"]
    cap_rows = [
        [t("label.median_words", lang), N(c["median_words"], 0)],
        [t("label.median_hashtags", lang), N(c["median_hashtags"], 0)],
        [t("label.cta_share", lang), P(c["cta_share"], 0)],
        [t("label.question_hooks", lang), P(c["question_hook_share"], 0)],
        [t("label.languages", lang), ", ".join(f"{k} ({v})" for k, v in c["languages"].items()) or "–"],
    ]
    blocks: list[Block] = [("table", [t("label.metric", lang), t("label.value", lang)], cap_rows),
                           group_table(c["length_buckets"], t("label.caption_words", lang)),
                           group_table(c["hashtag_buckets"], t("label.hashtag_count", lang))]
    out.append((t("report.captions", lang), blocks))

    def lift_table(items: list[dict], col: str, prefix: str = "") -> Block:
        return ("table", [col, t("label.uses", lang), perf_label, t("label.lift", lang)],
                [[prefix + i["item"], N(i["uses"], 0), perf_fmt(i["median_perf"]),
                  (N(i["lift"], 2) + "×") if i["lift"] is not None else "–"] for i in items])

    if res["hashtags"]:
        out.append((t("report.hashtags", lang), [lift_table(res["hashtags"][:10], "#", "#")]))
    if res["keywords"]:
        out.append((t("report.keywords", lang), [lift_table(res["keywords"][:10], t("label.keyword", lang))]))

    def post_table(posts: list[dict]) -> Block:
        return ("table", [t("label.date", lang), t("label.format", lang), perf_label, t("label.reach", lang),
                          t("label.caption", lang)],
                [[p["date"] or "–", t(f"fmt.{p['type']}", lang), perf_fmt(p["perf"]), N(p["reach"], 0),
                  p["caption"] or p["id"]] for p in posts])

    if res["top_posts"]:
        out.append((t("report.top_posts", lang), [post_table(res["top_posts"])]))
    if res["bottom_posts"]:
        out.append((t("report.bottom_posts", lang), [post_table(res["bottom_posts"])]))

    tr, gr, cad = res["trend"], res["growth"], res["cadence"]
    mrows = []
    if cad["median_gap_days"] is not None:
        mrows.append([t("label.median_gap", lang), N(cad["median_gap_days"])])
        mrows.append([t("label.max_gap", lang), f"{N(cad['max_gap_days'])} ({cad['max_gap_from']} → {cad['max_gap_to']})"])
    for k in ("perf_change_pct", "reach_change_pct", "views_change_pct"):
        if tr.get(k) is not None:
            mrows.append([t(f"label.{k}", lang), P(tr[k], 0).replace(fmt_num(tr[k], lang, 0), ("+" if tr[k] > 0 else "") + fmt_num(tr[k], lang, 0))])
    if gr:
        mrows.append([t("label.follower_change", lang), f"{N(gr['start'], 0)} → {N(gr['end'], 0)} ({gr['from']} → {gr['to']})"])
        mrows.append([t("label.weekly_growth", lang), P(gr["weekly_growth_pct"])])
    if mrows:
        out.append((t("report.trend_growth", lang), [("table", [t("label.metric", lang), t("label.value", lang)], mrows)]))
    out.append((t("report.next_steps_title", lang), [("p", t("report.next_steps", lang)), ("p", t("report.disclaimer", lang))]))
    return out


def _header(res: dict[str, Any], lang: str) -> tuple[str, str]:
    s = res["summary"]
    title = t("report.title", lang) + (f" — @{s['username']}" if s["username"] else "")
    meta = " · ".join(x for x in [
        f"{t('report.generated', lang)}: {res['generated_at']}",
        f"{t('report.period', lang)}: {s['period_start']} → {s['period_end']}" if s["period_start"] else "",
        f"{t('report.basis', lang)}: {t('perf.' + s['basis'], lang)}",
    ] if x)
    return title, meta


def _md_cell(x: Any) -> str:
    return str(x).replace("|", "\\|").replace("\n", " ")


def to_markdown(res: dict[str, Any], recs: list[dict], lang: str = "en") -> str:
    lang = normalize(lang)
    title, meta = _header(res, lang)
    lines = [f"# {title}", "", f"_{meta}_", ""]
    for heading, blocks in _sections(res, recs, lang):
        lines += [f"## {heading}", ""]
        for b in blocks:
            if b[0] == "p":
                lines += [b[1], ""]
            elif b[0] == "table":
                _, hdr, rows = b
                lines.append("| " + " | ".join(_md_cell(h) for h in hdr) + " |")
                lines.append("|" + "---|" * len(hdr))
                lines += ["| " + " | ".join(_md_cell(c) for c in r) + " |" for r in rows]
                lines.append("")
            elif b[0] == "recs":
                for i, r in enumerate(b[1], 1):
                    lines += [f"### {i}. [{t('prio.' + r['priority'], lang)}] {r['title']}", "", r["body"], ""]
    return "\n".join(lines).rstrip() + "\n"


_CSS = """
:root{--bg:#fafaf9;--fg:#1c1917;--muted:#78716c;--card:#fff;--line:#e7e5e4;--accent:#c2410c;
--high:#b91c1c;--medium:#b45309;--low:#15803d}
@media (prefers-color-scheme:dark){:root{--bg:#1c1917;--fg:#f5f5f4;--muted:#a8a29e;--card:#292524;
--line:#44403c;--accent:#fb923c;--high:#f87171;--medium:#fbbf24;--low:#4ade80}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans","Noto Sans Arabic","Noto Sans Devanagari",sans-serif}
main{max-width:980px;margin:0 auto;padding:24px 16px 64px}h1{font-size:1.7rem;margin:0 0 4px}
.meta{color:var(--muted);margin-bottom:24px}h2{font-size:1.2rem;margin:32px 0 12px;border-bottom:2px solid var(--accent);
padding-bottom:4px}.wrap{overflow-x:auto;margin-bottom:12px}table{border-collapse:collapse;width:100%;background:var(--card)}
th,td{padding:6px 10px;border-bottom:1px solid var(--line);text-align:start;vertical-align:top}
th{font-weight:600;color:var(--muted);font-size:.85rem}.rec{background:var(--card);border:1px solid var(--line);
border-inline-start:4px solid var(--p);border-radius:8px;padding:12px 16px;margin:10px 0}.rec h3{margin:0 0 6px;font-size:1rem}
.rec p{margin:0}.tag{font-size:.75rem;font-weight:700;color:var(--p);text-transform:uppercase;margin-inline-end:8px}
.high{--p:var(--high)}.medium{--p:var(--medium)}.low{--p:var(--low)}
"""


def to_html(res: dict[str, Any], recs: list[dict], lang: str = "en") -> str:
    lang = normalize(lang)
    e = html.escape
    title, meta = _header(res, lang)
    parts = [f'<!doctype html><html lang="{lang}" dir="{"rtl" if lang in RTL else "ltr"}"><head><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             f"<title>{e(title)}</title><style>{_CSS}</style></head><body><main>",
             f"<h1>{e(title)}</h1><div class='meta'>{e(meta)}</div>"]
    for heading, blocks in _sections(res, recs, lang):
        parts.append(f"<h2>{e(heading)}</h2>")
        for b in blocks:
            if b[0] == "p":
                parts.append(f"<p>{e(b[1])}</p>")
            elif b[0] == "table":
                _, hdr, rows = b
                parts.append("<div class='wrap'><table><thead><tr>" + "".join(f"<th>{e(str(h))}</th>" for h in hdr)
                             + "</tr></thead><tbody>"
                             + "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in rows)
                             + "</tbody></table></div>")
            elif b[0] == "recs":
                for r in b[1]:
                    parts.append(f"<div class='rec {r['priority']}'><h3><span class='tag'>"
                                 f"{e(t('prio.' + r['priority'], lang))}</span>{e(r['title'])}</h3><p>{e(r['body'])}</p></div>")
    parts.append("</main></body></html>")
    return "\n".join(parts)
