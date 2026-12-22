"""X (Twitter) live search, read with your own logged-in session. Read-only.

Checked against x.com on 2026-12-21: each result is an <article>, the text is in
its [lang] element, and the first /<user>/status/<id> link (not /photo/) is the
permalink. The page shows only relative times ("16h"), so the post time is
decoded from the tweet id, which embeds its creation time.
"""

from __future__ import annotations

import datetime as dt
import time
import urllib.parse

from playwright.sync_api import BrowserContext
from playwright.sync_api import Error as PWError

from ..log import log
from ..models import RawPost

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_TWITTER_EPOCH_MS = 1288834974657

_JS_READ = r"""
() => [...document.querySelectorAll('article')].map(a => {
  const link = [...a.querySelectorAll('a[href*="/status/"]')]
      .map(l => l.getAttribute('href')).find(h => /^\/[^/]+\/status\/\d+$/.test(h));
  const body = a.querySelector('[lang]');
  return link ? {link, text: body ? body.innerText : ''} : null;
}).filter(Boolean)
"""


def _id_time(status_id: str) -> str:
    try:
        ms = (int(status_id) >> 22) + _TWITTER_EPOCH_MS
    except ValueError:
        return ""
    return dt.datetime.fromtimestamp(ms / 1000, IST).isoformat(timespec="minutes")


def fetch(ctx: BrowserContext, queries: list[str], max_age_days: int, scrolls: int, deadline: float) -> list[RawPost]:
    page = ctx.new_page()
    since = (dt.date.today() - dt.timedelta(days=max_age_days)).isoformat()
    posts: dict[str, RawPost] = {}
    for q in queries:
        if time.time() > deadline:
            log("x", "time budget used up, stopping", error=True)
            break
        url = "https://x.com/search?" + urllib.parse.urlencode({"q": f"{q} since:{since}", "src": "typed_query", "f": "live"})
        try:
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(5000)
            if "/login" in page.url or "/i/flow/login" in page.url:
                log("x", "FAILED: not logged in to X; run `uv run househunt login`", error=True)
                break
            before = len(posts)
            for _ in range(scrolls):
                for r in page.evaluate(_JS_READ):
                    sid = r["link"].rsplit("/", 1)[-1]
                    if sid in posts or not r["text"].strip():
                        continue
                    posts[sid] = RawPost(
                        source="x",
                        url="https://x.com" + r["link"],
                        text=r["text"],
                        author="@" + r["link"].split("/")[1],
                        posted_at=_id_time(sid),
                        where=f"X search '{q}'",
                    )
                page.mouse.wheel(0, 3000)
                page.wait_for_timeout(1500)
            log("x", f"'{q}': {len(posts) - before} new posts")
        except PWError as e:
            msg = str(e).splitlines()[0]
            if "ERR_HTTP_RESPONSE_CODE_FAILURE" in msg:
                # Seen when the profile is logged out: X rejects search outright.
                log("x", "FAILED: X refused search (usually means not logged in; run `uv run househunt login`)", error=True)
                break
            log("x", f"FAILED '{q}': {msg}", error=True)
    page.close()
    return list(posts.values())
