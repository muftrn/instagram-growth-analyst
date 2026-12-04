"""Rule-based, explainable recommendations. Every rule cites the number that triggered it."""
from __future__ import annotations

from typing import Any

from .i18n import fmt_num, t

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
FEED_FORMATS = ("REEL", "CAROUSEL", "IMAGE")


def recommend(res: dict[str, Any], lang: str = "en") -> list[dict[str, Any]]:
    s, bm, fmts, cap = res["summary"], res["benchmarks"], res["formats"], res["captions"]
    recs: list[dict[str, Any]] = []

    def N(x: Any, d: int = 1) -> str:
        return fmt_num(x, lang, d)

    def fname(code: str) -> str:
        return t(f"fmt.{code}", lang)

    def add(rid: str, prio: str, cat: str, **kw: Any) -> None:
        recs.append({"id": rid, "priority": prio, "category": cat, "params": kw,
                     "title": t(f"rec.{rid}.title", lang, **kw), "body": t(f"rec.{rid}.body", lang, **kw)})

    n = s["posts"]
    mg = int(bm["min_group"])
    if n < bm["min_posts"]:
        add("low_data", "high", "data", n=n, min=int(bm["min_posts"]))

    # ---- format mix
    def ranked_by(metric: str) -> list[tuple[str, dict]]:
        ok = [(k, v) for k, v in fmts.items() if k in FEED_FORMATS and v["count"] >= mg and v.get(metric)]
        return sorted(ok, key=lambda kv: kv[1][metric], reverse=True)

    rp = ranked_by("median_perf")
    if len(rp) >= 2:
        (b, bv), (o, ov) = rp[0], rp[1]
        lift = bv["median_perf"] / ov["median_perf"]
        if lift >= bm["format_lift"] and bv["share_of_posts"] < 60:
            add("format_mix", "high", "format", best=fname(b), other=fname(o), lift=N(lift),
                share=N(bv["share_of_posts"], 0))
    rr = ranked_by("median_reach")
    if len(rr) >= 2 and (not rp or rr[0][0] != rp[0][0]):
        (b, bv), (o, ov) = rr[0], rr[1]
        lift = bv["median_reach"] / ov["median_reach"]
        if lift >= bm["format_lift"]:
            add("format_reach", "medium", "format", best=fname(b), other=fname(o), lift=N(lift))
    if n >= 5 and "REEL" not in fmts:
        add("missing_reels", "high", "format")

    # ---- engagement quality
    if s["median_save_rate"] is not None and s["median_save_rate"] < bm["save_rate_low"]:
        add("low_saves", "high", "content", value=N(s["median_save_rate"], 2), target=N(bm["save_rate_low"]))
    if s["median_share_rate"] is not None and s["median_share_rate"] < bm["share_rate_low"]:
        add("low_shares", "high", "content", value=N(s["median_share_rate"], 2), target=N(bm["share_rate_low"]))
    if s["median_comment_rate"] is not None and s["median_comment_rate"] < bm["comment_rate_low"]:
        add("low_comments", "medium", "community", value=N(s["median_comment_rate"], 2))

    # ---- reach & conversion
    if s["median_reach_ratio"] is not None and s["median_reach_ratio"] < bm["reach_ratio_low"]:
        add("low_reach", "high", "reach", value=N(s["median_reach_ratio"] * 100, 0))
    if s["median_follow_rate"] is not None and s["median_follow_rate"] < bm["follow_rate_low"]:
        add("low_follow", "high", "profile", value=N(s["median_follow_rate"], 2))
    if s["median_watch_ratio"] is not None and s["median_watch_ratio"] < bm["watch_ratio_low"]:
        add("low_watch", "high", "video", value=N(s["median_watch_ratio"] * 100, 0))

    # ---- consistency & timing
    if s["posts_per_week"] is not None and s["posts_per_week"] < bm["posts_per_week_min"]:
        add("cadence", "high", "consistency", value=N(s["posts_per_week"]), target=int(bm["posts_per_week_min"]))
    cad = res["cadence"]
    if cad["max_gap_days"] is not None and cad["max_gap_days"] > bm["max_gap_days"]:
        add("gaps", "medium", "consistency", days=N(cad["max_gap_days"], 0),
            start=cad["max_gap_from"], end=cad["max_gap_to"])
    tm = res["timing"]
    if tm["best_weekdays"] or tm["best_hours"]:
        days = ", ".join(t(f"wd.{d}", lang) for d in tm["best_weekdays"][:2]) or "–"
        hours = ", ".join(tm["best_hours"][:2]) or "–"
        add("best_time", "low", "timing", days=days, hours=hours, tz=tm["timezone"])

    # ---- captions & hashtags
    mh = cap["median_hashtags"]
    if mh is not None and mh > bm["hashtags_max"]:
        add("hashtags_many", "medium", "discovery", value=N(mh, 0))
    elif mh == 0 and n >= 5:
        add("hashtags_none", "low", "discovery")
    if cap["cta_share"] is not None and cap["cta_share"] < bm["cta_share_min"]:
        w, wo = cap["with_cta"]["median_perf"], cap["without_cta"]["median_perf"]
        add("cta_low", "medium", "community", value=N(cap["cta_share"], 0),
            with_cta=N(w, 2), without_cta=N(wo, 2))
    lb = {k: v for k, v in cap["length_buckets"].items() if v["count"] >= mg and v["median_perf"]}
    overall = s["median_perf"]
    if len(lb) >= 2 and overall:
        best_k, best_v = max(lb.items(), key=lambda kv: kv[1]["median_perf"])
        lift = best_v["median_perf"] / overall
        if lift >= bm["caption_lift"]:
            add("caption_length", "low", "content", bucket=best_k, lift=N(lift))

    good_kw = [k["item"] for k in res["keywords"] if (k["lift"] or 0) >= 1.3][:6]
    if good_kw:
        add("topics", "medium", "content", topics=", ".join(good_kw))
    good_tags = ["#" + h["item"] for h in res["hashtags"] if (h["lift"] or 0) >= 1.3][:6]
    if good_tags:
        add("top_hashtags", "low", "discovery", tags=" ".join(good_tags))

    # ---- momentum
    tr = res["trend"]
    ch = tr.get("reach_change_pct") if tr.get("reach_change_pct") is not None else tr.get("perf_change_pct")
    if ch is not None and ch <= bm["trend_alert_pct"]:
        add("trend_down", "high", "momentum", value=N(abs(ch), 0))
    elif ch is not None and ch >= bm["trend_good_pct"]:
        add("trend_up", "low", "momentum", value=N(ch, 0))
    if res["outliers"]:
        o = res["outliers"][0]
        add("remix_outliers", "medium", "content", n=len(res["outliers"]),
            example=(o.get("hook") or o["caption"] or o["id"])[:80], date=o["date"] or "")
    g = res["growth"].get("weekly_growth_pct")
    if g is not None and g < bm["weekly_growth_low_pct"]:
        add("growth_slow", "medium", "growth", value=N(g, 2), target=N(bm["weekly_growth_low_pct"]))

    recs.sort(key=lambda r: PRIORITY_ORDER[r["priority"]])
    return recs
