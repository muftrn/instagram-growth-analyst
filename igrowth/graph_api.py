"""Optional: pull your OWN account's posts and insights from the official Instagram API.

Requires a Professional (Business/Creator) account and an access token:
  * Instagram API with Instagram Login  -> host graph.instagram.com, user id "me"
  * Instagram API with Facebook Login   -> host graph.facebook.com, the IG user id

Only official endpoints are used. No scraping, no other people's private data.
Metric names change between API versions, so each metric is requested
individually when a batch request fails and unknown metrics are skipped.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any

DEFAULT_VERSION = "v23.0"
MEDIA_FIELDS = "id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count"
REEL_METRICS = ["reach", "saved", "shares", "views", "total_interactions", "ig_reels_avg_watch_time"]
FEED_METRICS = ["reach", "saved", "shares", "views", "total_interactions", "follows", "profile_visits"]
RENAME = {"saved": "saves", "like_count": "likes", "comments_count": "comments", "profile_visits": "profile_visits"}


class GraphError(RuntimeError):
    pass


class GraphClient:
    def __init__(self, token: str, host: str = "graph.instagram.com", version: str = DEFAULT_VERSION,
                 timeout: int = 30, opener=None):
        self.token, self.base, self.timeout = token, f"https://{host}/{version}", timeout
        self._open = opener or urllib.request.urlopen

    def get(self, path_or_url: str, **params: Any) -> dict[str, Any]:
        if path_or_url.startswith("http"):
            url = path_or_url
        else:
            params["access_token"] = self.token
            url = f"{self.base}/{path_or_url.lstrip('/')}?{urllib.parse.urlencode(params)}"
        try:
            with self._open(url, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", str(e))
            except Exception:
                msg = str(e)
            raise GraphError(msg) from None

    def profile(self, user_id: str = "me") -> dict[str, Any]:
        return self.get(user_id, fields="id,username,followers_count,follows_count,media_count,biography")

    def media(self, user_id: str = "me", limit: int = 100) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        page = self.get(f"{user_id}/media", fields=MEDIA_FIELDS, limit=min(limit, 50))
        while True:
            out.extend(page.get("data", []))
            nxt = page.get("paging", {}).get("next")
            if len(out) >= limit or not nxt:
                return out[:limit]
            page = self.get(nxt)

    def insights(self, media: dict[str, Any]) -> dict[str, Any]:
        is_reel = media.get("media_product_type") == "REELS" or media.get("media_type") == "VIDEO"
        metrics = REEL_METRICS if is_reel else FEED_METRICS
        try:
            return _parse_insights(self.get(f"{media['id']}/insights", metric=",".join(metrics)))
        except GraphError:
            vals: dict[str, Any] = {}
            for m in metrics:
                try:
                    vals.update(_parse_insights(self.get(f"{media['id']}/insights", metric=m)))
                except GraphError:
                    continue
            return vals


def _parse_insights(resp: dict[str, Any]) -> dict[str, Any]:
    vals = {}
    for item in resp.get("data", []):
        v = item.get("values", [{}])[0].get("value") if item.get("values") else item.get("total_value", {}).get("value")
        if v is not None:
            vals[item["name"]] = v
    return vals


def flatten(media: dict[str, Any], ins: dict[str, Any]) -> dict[str, Any]:
    rec = {RENAME.get(k, k): v for k, v in media.items()}
    for k, v in ins.items():
        if k == "ig_reels_avg_watch_time":
            rec["avg_watch"] = v / 1000 if isinstance(v, (int, float)) else None
        elif k != "total_interactions":
            rec[RENAME.get(k, k)] = v
    return rec


def fetch(token: str, user_id: str = "me", host: str = "graph.instagram.com", version: str = DEFAULT_VERSION,
          limit: int = 100, with_insights: bool = True, log=print) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    c = GraphClient(token, host, version)
    prof = c.profile(user_id)
    items = c.media(user_id, limit)
    posts = []
    for i, m in enumerate(items, 1):
        ins = c.insights(m) if with_insights else {}
        posts.append(flatten(m, ins))
        if log and i % 10 == 0:
            log(f"  {i}/{len(items)}")
    profile = {
        "username": prof.get("username", ""),
        "followers": prof.get("followers_count"),
        "following": prof.get("follows_count"),
        "bio": prof.get("biography", ""),
        "follower_history": [{"date": datetime.now().strftime("%Y-%m-%d"), "followers": prof.get("followers_count")}],
    }
    return profile, posts
