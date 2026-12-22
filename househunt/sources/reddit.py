"""Reddit, through its official API (app-only OAuth).

Reddit blocks anonymous scripts from this network ("blocked by network
security", checked Dec 2026), so this source runs only when you set
REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET from an app you create at
https://www.reddit.com/prefs/apps (type: script). Without them it is skipped
and the skip is reported.
"""

from __future__ import annotations

import datetime as dt
import os
import time

import httpx

from ..log import log
from ..models import RawPost

UA = "househunt/0.1 (personal rental search script)"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def fetch(subreddits: list[str], queries: list[str], max_age_days: int, deadline: float) -> list[RawPost]:
    cid, secret = os.environ.get("REDDIT_CLIENT_ID"), os.environ.get("REDDIT_CLIENT_SECRET")
    if not cid or not secret:
        log("reddit", "SKIPPED: REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET not set (see README)", error=True)
        return []
    try:
        tok = httpx.post(
            "https://www.reddit.com/api/v1/access_token",
            auth=(cid, secret), data={"grant_type": "client_credentials"},
            headers={"User-Agent": UA}, timeout=30,
        )
        tok.raise_for_status()
        token = tok.json()["access_token"]
    except (httpx.HTTPError, KeyError, ValueError) as e:
        log("reddit", f"FAILED to get an API token: {e}", error=True)
        return []

    cutoff = time.time() - max_age_days * 86400
    posts: list[RawPost] = []
    headers = {"User-Agent": UA, "Authorization": f"bearer {token}"}
    with httpx.Client(headers=headers, timeout=30) as client:
        for sub in subreddits:
            for q in queries:
                if time.time() > deadline:
                    log("reddit", "time budget used up, stopping")
                    return posts
                try:
                    r = client.get(
                        f"https://oauth.reddit.com/r/{sub}/search",
                        params={"q": q, "restrict_sr": 1, "sort": "new", "t": "month", "limit": 100, "raw_json": 1},
                    )
                    r.raise_for_status()
                    children = r.json()["data"]["children"]
                except (httpx.HTTPError, KeyError, ValueError) as e:
                    log("reddit", f"FAILED r/{sub} '{q}': {e}", error=True)
                    continue
                kept = 0
                for c in children:
                    d = c["data"]
                    if d.get("created_utc", 0) < cutoff:
                        continue
                    kept += 1
                    posts.append(RawPost(
                        source="reddit",
                        url="https://www.reddit.com" + d["permalink"],
                        text=f"{d.get('title', '')}\n{d.get('selftext', '')}",
                        author="u/" + d.get("author", ""),
                        posted_at=dt.datetime.fromtimestamp(d["created_utc"], IST).isoformat(timespec="minutes"),
                        where=f"r/{sub} search '{q}'",
                    ))
                log("reddit", f"r/{sub} '{q}': {len(children)} results, {kept} recent")
                time.sleep(1.0)
    return posts
