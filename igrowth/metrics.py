"""Deterministic Instagram metrics. No network, no LLM: same input -> same numbers."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from statistics import median
from typing import Any, Callable, Iterable

from .loaders import Post, Profile
from .text import analyze_caption

BENCHMARKS_FILE = Path(__file__).with_name("benchmarks.json")
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
HOUR_BLOCKS = [(0, 6), (6, 9), (9, 12), (12, 15), (15, 18), (18, 21), (21, 24)]
_TZ_FALLBACK = {
    "europe/istanbul": 3, "turkey": 3, "utc": 0, "gmt": 0, "europe/london": 0, "europe/berlin": 1,
    "europe/paris": 1, "europe/madrid": 1, "europe/rome": 1, "europe/moscow": 3, "asia/dubai": 4,
    "asia/riyadh": 3, "asia/kolkata": 5.5, "asia/jakarta": 7, "asia/tokyo": 9,
    "america/sao_paulo": -3, "america/mexico_city": -6, "america/new_york": -5, "america/los_angeles": -8,
}


def load_benchmarks(override: str | Path | dict | None = None) -> dict[str, float]:
    bm = json.loads(BENCHMARKS_FILE.read_text("utf-8"))
    bm.pop("_note", None)
    if isinstance(override, dict):
        bm.update(override)
    elif override:
        bm.update({k: v for k, v in json.loads(Path(override).read_text("utf-8")).items() if not k.startswith("_")})
    return bm


def get_tz(name: str | None) -> tzinfo | None:
    if not name:
        return None
    m = re.fullmatch(r"(?:UTC|GMT)?\s*([+-])(\d{1,2})(?::?(\d{2}))?", name.strip(), re.I)
    if m:
        sign = 1 if m.group(1) == "+" else -1
        return timezone(sign * timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0)))
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        off = _TZ_FALLBACK.get(name.strip().casefold())
        if off is not None:
            return timezone(timedelta(hours=off))
        raise ValueError(f"Unknown time zone '{name}'. Use an offset like +03:00 or run: pip install tzdata")


def _med(xs: Iterable[float | None]) -> float | None:
    vals = [x for x in xs if x is not None]
    return median(vals) if vals else None


def _div(a: float | None, b: float | None) -> float | None:
    return a / b if a is not None and b else None


def _pct(x: float | None) -> float | None:
    return x * 100 if x is not None else None


def _r(x: Any, d: int = 2) -> Any:
    return round(x, d) if isinstance(x, float) else x


def _change(a: float | None, b: float | None) -> float | None:
    return (b - a) / a * 100 if a and b is not None else None


def post_metrics(p: Post, followers: float | None, basis: str) -> dict[str, Any]:
    parts = [x for x in (p.likes, p.comments, p.saves, p.shares) if x is not None]
    eng = sum(parts) if parts else None
    if basis == "reach":
        er = _pct(_div(eng, p.reach))
    elif basis == "followers":
        er = _pct(_div(eng, followers))
    else:
        er = None
    perf = er if basis in ("reach", "followers") else (eng if basis == "engagement" else p.views)
    return {
        "engagement": eng,
        "er": er,
        "perf": perf,
        "save_rate": _pct(_div(p.saves, p.reach)),
        "share_rate": _pct(_div(p.shares, p.reach)),
        "comment_rate": _pct(_div(p.comments, p.reach)),
        "follow_rate": _pct(_div(p.follows, p.reach)),
        "reach_ratio": _div(p.reach, followers),
        "watch_ratio": min(_div(p.avg_watch, p.duration), 1.5) if _div(p.avg_watch, p.duration) is not None else None,
    }


def _stats(rows: list[dict]) -> dict[str, Any]:
    return {
        "count": len(rows),
        "median_perf": _r(_med(r["m"]["perf"] for r in rows), 3),
        "median_reach": _r(_med(r["post"].reach for r in rows), 0),
        "median_views": _r(_med(r["post"].views for r in rows), 0),
        "median_save_rate": _r(_med(r["m"]["save_rate"] for r in rows), 3),
        "median_share_rate": _r(_med(r["m"]["share_rate"] for r in rows), 3),
    }


def _group(rows: list[dict], key: Callable[[dict], Any]) -> dict[str, dict]:
    g: dict[Any, list] = defaultdict(list)
    for r in rows:
        k = key(r)
        if k is not None:
            g[k].append(r)
    return {str(k): _stats(v) for k, v in g.items()}


def _hour_block(h: int) -> str:
    for a, b in HOUR_BLOCKS:
        if a <= h < b:
            return f"{a:02d}-{b:02d}"
    return "?"


def _bucket(n: int, edges: list[tuple[int, int, str]]) -> str:
    for lo, hi, label in edges:
        if lo <= n <= hi:
            return label
    return edges[-1][2]


WORD_BUCKETS = [(0, 20, "0-20"), (21, 60, "21-60"), (61, 150, "61-150"), (151, 10**9, "150+")]
TAG_BUCKETS = [(0, 0, "0"), (1, 5, "1-5"), (6, 10, "6-10"), (11, 10**9, "11+")]


def _post_brief(r: dict, caption_len: int = 140) -> dict[str, Any]:
    p: Post = r["post"]
    cap = " ".join(p.caption.split())
    return {
        "id": p.id,
        "date": r["local"].strftime("%Y-%m-%d %H:%M") if r["local"] else None,
        "type": p.media_type,
        "caption": cap[:caption_len] + ("…" if len(cap) > caption_len else ""),
        "hook": r["cap"]["hook"][:100],
        "perf": _r(r["m"]["perf"], 3),
        "reach": p.reach,
        "views": p.views,
        "saves": p.saves,
        "shares": p.shares,
        "comments": p.comments,
        "url": p.url,
    }


def _best(groups: dict[str, dict], min_count: int) -> list[str]:
    ok = [(k, v) for k, v in groups.items() if v["count"] >= min_count and v["median_perf"] is not None]
    ok.sort(key=lambda kv: kv[1]["median_perf"], reverse=True)
    return [k for k, _ in ok]


def _lift_table(rows: list[dict], items: Callable[[dict], Iterable[str]], overall: float | None,
                min_uses: int, limit: int = 15) -> list[dict]:
    perf_by: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r["m"]["perf"] is None:
            continue
        for it in set(items(r)):
            perf_by[it].append(r["m"]["perf"])
    out = []
    for k, vals in perf_by.items():
        if len(vals) >= min_uses:
            med = median(vals)
            out.append({"item": k, "uses": len(vals), "median_perf": _r(med, 3),
                        "lift": _r(med / overall, 2) if overall else None})
    out.sort(key=lambda x: (x["lift"] or 0, x["uses"]), reverse=True)
    return out[:limit]


def analyze(posts: list[Post], profile: Profile | None = None, tz: str | None = None,
            benchmarks: str | Path | dict | None = None) -> dict[str, Any]:
    profile = profile or Profile()
    bm = load_benchmarks(benchmarks)
    tzi = get_tz(tz or profile.timezone)
    feed = [p for p in posts if p.media_type != "STORY"]
    stories = len(posts) - len(feed)

    followers = profile.followers
    if not followers and profile.follower_history:
        followers = profile.follower_history[-1][1]

    n = len(feed)
    reach_cov = sum(1 for p in feed if p.reach) / n if n else 0
    has_eng = any(x is not None for p in feed for x in (p.likes, p.comments, p.saves, p.shares))
    if reach_cov >= 0.6 and has_eng:
        basis = "reach"
    elif followers and has_eng:
        basis = "followers"
    elif has_eng:
        basis = "engagement"
    elif any(p.views for p in feed):
        basis = "views"
    else:
        basis = "none"

    rows = []
    for p in feed:
        local = None
        if p.timestamp:
            local = p.timestamp.astimezone(tzi) if (tzi and p.timestamp.tzinfo) else p.timestamp
        rows.append({"post": p, "m": post_metrics(p, followers, basis), "local": local,
                     "cap": analyze_caption(p.caption)})
    timed = sorted((r for r in rows if r["local"]), key=lambda r: r["local"].replace(tzinfo=None))

    # ---- summary
    first = timed[0]["local"] if timed else None
    last = timed[-1]["local"] if timed else None
    days = ((last.replace(tzinfo=None) - first.replace(tzinfo=None)).days + 1) if timed else None
    ppw = len(timed) / max(days, 7) * 7 if days else None
    overall_perf = _med(r["m"]["perf"] for r in rows)
    summary = {
        "username": profile.username,
        "posts": n,
        "stories": stories,
        "period_start": first.strftime("%Y-%m-%d") if first else None,
        "period_end": last.strftime("%Y-%m-%d") if last else None,
        "days": days,
        "posts_per_week": _r(ppw),
        "followers": followers,
        "basis": basis,
        "median_er": _r(_med(r["m"]["er"] for r in rows), 3),
        "median_perf": _r(overall_perf, 3),
        "median_reach": _r(_med(p.reach for p in feed), 0),
        "median_views": _r(_med(p.views for p in feed), 0),
        "median_save_rate": _r(_med(r["m"]["save_rate"] for r in rows), 3),
        "median_share_rate": _r(_med(r["m"]["share_rate"] for r in rows), 3),
        "median_comment_rate": _r(_med(r["m"]["comment_rate"] for r in rows), 3),
        "median_follow_rate": _r(_med(r["m"]["follow_rate"] for r in rows), 3),
        "median_reach_ratio": _r(_med(r["m"]["reach_ratio"] for r in rows), 3),
        "median_watch_ratio": _r(_med(r["m"]["watch_ratio"] for r in rows if r["post"].media_type == "REEL"), 3),
        "total_follows": sum(p.follows for p in feed if p.follows) or None,
    }

    # ---- formats
    formats = _group(rows, lambda r: r["post"].media_type)
    for v in formats.values():
        v["share_of_posts"] = _r(v["count"] / n * 100, 1) if n else None

    # ---- timing
    min_group = int(bm["min_group"])
    weekdays = _group(timed, lambda r: WEEKDAYS[r["local"].weekday()])
    hours = _group(timed, lambda r: _hour_block(r["local"].hour))
    timing = {"weekday": weekdays, "hour_block": hours,
              "best_weekdays": _best(weekdays, min_group)[:3], "best_hours": _best(hours, min_group)[:3],
              "timezone": tz or profile.timezone or "as-exported"}

    # ---- captions
    caps = [r["cap"] for r in rows]
    langs = Counter(c["language"] for c in caps if c["language"] != "und")
    captions = {
        "length_buckets": _group(rows, lambda r: _bucket(r["cap"]["words"], WORD_BUCKETS)),
        "hashtag_buckets": _group(rows, lambda r: _bucket(r["cap"]["hashtag_count"], TAG_BUCKETS)),
        "cta_share": _r(sum(c["has_cta"] for c in caps) / n * 100, 1) if n else None,
        "question_hook_share": _r(sum(c["hook_question"] for c in caps) / n * 100, 1) if n else None,
        "median_hashtags": _med(c["hashtag_count"] for c in caps),
        "median_words": _med(c["words"] for c in caps),
        "languages": dict(langs.most_common()),
        "with_cta": _stats([r for r in rows if r["cap"]["has_cta"]]),
        "without_cta": _stats([r for r in rows if not r["cap"]["has_cta"]]),
    }
    hashtags = _lift_table(rows, lambda r: r["cap"]["hashtags"], overall_perf, 2)
    keywords = _lift_table(rows, lambda r: r["cap"]["keywords"], overall_perf, max(3, n // 15))
    tag_usage = Counter(h for c in caps for h in set(c["hashtags"]))

    # ---- cadence
    gaps = []
    for a, b in zip(timed, timed[1:]):
        gaps.append((b["local"].replace(tzinfo=None) - a["local"].replace(tzinfo=None)).total_seconds() / 86400)
    max_gap_i = max(range(len(gaps)), key=lambda i: gaps[i]) if gaps else None
    cadence = {
        "median_gap_days": _r(_med(gaps), 1),
        "max_gap_days": _r(gaps[max_gap_i], 1) if max_gap_i is not None else None,
        "max_gap_from": timed[max_gap_i]["local"].strftime("%Y-%m-%d") if max_gap_i is not None else None,
        "max_gap_to": timed[max_gap_i + 1]["local"].strftime("%Y-%m-%d") if max_gap_i is not None else None,
    }

    # ---- trend (first half vs second half of the period)
    trend: dict[str, Any] = {}
    if len(timed) >= 6:
        h = len(timed) // 2
        a, b = timed[:h], timed[-h:]
        trend = {
            "perf_change_pct": _r(_change(_med(r["m"]["perf"] for r in a), _med(r["m"]["perf"] for r in b)), 1),
            "reach_change_pct": _r(_change(_med(r["post"].reach for r in a), _med(r["post"].reach for r in b)), 1),
            "views_change_pct": _r(_change(_med(r["post"].views for r in a), _med(r["post"].views for r in b)), 1),
        }

    # ---- follower growth
    growth: dict[str, Any] = {}
    hist = profile.follower_history
    if len(hist) >= 2:
        (d0, f0), (d1, f1) = hist[0], hist[-1]
        gdays = max((d1.replace(tzinfo=None) - d0.replace(tzinfo=None)).days, 1)
        weekly = ((f1 / f0) ** (7 / gdays) - 1) * 100 if f0 > 0 and f1 > 0 else None
        growth = {"from": d0.strftime("%Y-%m-%d"), "to": d1.strftime("%Y-%m-%d"), "start": f0, "end": f1,
                  "change": f1 - f0, "weekly_growth_pct": _r(weekly, 3)}

    # ---- top / bottom / outliers
    ranked = sorted((r for r in rows if r["m"]["perf"] is not None), key=lambda r: r["m"]["perf"], reverse=True)
    outliers = []
    if overall_perf and len(ranked) >= 5:
        outliers = [_post_brief(r) for r in ranked if r["m"]["perf"] >= 2 * overall_perf][:5]

    result = {
        "version": 1,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "summary": summary,
        "formats": formats,
        "timing": timing,
        "captions": captions,
        "hashtags": hashtags,
        "most_used_hashtags": [{"item": k, "uses": v} for k, v in tag_usage.most_common(10)],
        "keywords": keywords,
        "cadence": cadence,
        "trend": trend,
        "growth": growth,
        "top_posts": [_post_brief(r) for r in ranked[:5]],
        "bottom_posts": [_post_brief(r) for r in ranked[-5:][::-1]] if len(ranked) >= 10 else [],
        "outliers": outliers,
        "benchmarks": bm,
        "profile": {"username": profile.username, "niche": profile.niche, "language": profile.language,
                    "goal": profile.goal, "bio": profile.bio, "followers": followers},
        # Long-form context an LLM agent can use for qualitative analysis.
        "llm_context": {
            "top_captions": [{"perf": _r(r["m"]["perf"], 3), "type": r["post"].media_type,
                              "caption": r["post"].caption[:800]} for r in ranked[:8]],
            "bottom_captions": [{"perf": _r(r["m"]["perf"], 3), "type": r["post"].media_type,
                                 "caption": r["post"].caption[:800]} for r in ranked[-8:][::-1]]
            if len(ranked) >= 16 else [],
            "hooks_top": [r["cap"]["hook"] for r in ranked[:10] if r["cap"]["hook"]],
            "hooks_bottom": [r["cap"]["hook"] for r in ranked[-10:] if r["cap"]["hook"]] if len(ranked) >= 20 else [],
        },
    }
    result["score"] = _score(result, bm)
    return result


def _clip(x: float) -> float:
    return max(0.0, min(1.0, x))


def _score(res: dict[str, Any], bm: dict[str, float]) -> dict[str, Any]:
    s, comps = res["summary"], {}
    if s["median_er"] is not None:
        good = bm["er_reach_good"] if s["basis"] == "reach" else bm["er_followers_good"]
        comps["engagement"] = _clip(s["median_er"] / good)
    if s["median_save_rate"] is not None or s["median_share_rate"] is not None:
        target = 2 * (bm["save_rate_low"] + bm["share_rate_low"])
        comps["saves_shares"] = _clip(((s["median_save_rate"] or 0) + (s["median_share_rate"] or 0)) / target)
    if s["median_reach_ratio"] is not None:
        comps["reach"] = _clip(s["median_reach_ratio"] / bm["reach_ratio_good"])
    if s["posts_per_week"] is not None:
        c = _clip(s["posts_per_week"] / bm["posts_per_week_good"])
        gap = res["cadence"]["max_gap_days"]
        if gap is not None and gap > bm["max_gap_days"]:
            c *= 0.7
        comps["consistency"] = c
    wk = res["growth"].get("weekly_growth_pct")
    ch = res["trend"].get("perf_change_pct")
    if wk is not None:
        comps["momentum"] = _clip(wk / (2 * bm["weekly_growth_low_pct"]))
    elif ch is not None:
        comps["momentum"] = _clip(0.5 + ch / 100)
    total = round(100 * sum(comps.values()) / len(comps)) if comps else None
    return {"total": total, "components": {k: round(v * 100) for k, v in comps.items()}}
