"""'Flat And Flatmates Bangalore' (Telegram t.me/HousingBangalore, ~26K subscribers).

Its posts are mirrored on a Blogger site with a public RSS feed (checked 2026-12-21;
robots.txt allows it). Posts cover all of Bangalore and mix whole flats with rooms,
flatmates and sales; the normal filters sort them out.

Every post carries the same "NO BROKERAGE / OWNER WHATSAPP" banner written by the
channel's operator, so the owner claim is the relayer's, not verified: these leads are
marked relay=True and land in the "unclear broker" table.
"""

from __future__ import annotations

import datetime as dt
import email.utils
import html
import re
import time
import xml.etree.ElementTree as ET

import httpx

from ..log import log
from ..models import RawPost

FEED = "https://www.housingbangalore.com/feeds/posts/default"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
# The banner and click-bait lines repeated in every post: drop them so they don't skew parsing.
_BOILER = re.compile(
    r"NO BROKERAGE!*|CLICK ANYWHERE ON THIS LINE[^.!]*[.!]*|Don't miss your chance of renting out this[^.]*\.|"
    r"We recommend that you should drop a message on Whatsapp", re.I)


def _text(desc: str) -> str:
    t = html.unescape(re.sub(r"<br\s*/?>|</p>|</div>", "\n", desc))
    t = re.sub(r"<[^>]+>", " ", t).replace("\xa0", " ")
    t = _BOILER.sub(" ", t)
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def fetch(max_age_days: int, deadline: float, page_size: int = 150) -> list[RawPost]:
    cutoff = dt.datetime.now(IST) - dt.timedelta(days=max_age_days)
    posts: list[RawPost] = []
    start = 1
    with httpx.Client(headers={"User-Agent": UA}, timeout=60, follow_redirects=True) as client:
        while time.time() < deadline:
            try:
                r = client.get(FEED, params={"alt": "rss", "max-results": page_size, "start-index": start})
                r.raise_for_status()
                items = ET.fromstring(r.content).findall("./channel/item")
            except (httpx.HTTPError, ET.ParseError) as e:
                log("housingbangalore", f"FAILED feed page starting {start}: {e}", error=True)
                break
            if not items:
                break
            older = 0
            for it in items:
                when = email.utils.parsedate_to_datetime(it.findtext("pubDate") or "")
                when = when.astimezone(IST) if when else None
                if when and when < cutoff:
                    older += 1
                    continue
                title = html.unescape(it.findtext("title") or "")
                posts.append(RawPost(
                    source="housingbangalore",
                    url=it.findtext("link") or "",
                    text=f"{title}\n{_text(it.findtext('description') or '')}",
                    author="HousingBangalore channel",
                    posted_at=when.isoformat(timespec="minutes") if when else "",
                    where="Telegram 'Flat And Flatmates Bangalore' (via its RSS)",
                    relay=True,
                ))
            log("housingbangalore", f"feed items {start}-{start + len(items) - 1}: {len(items) - older} recent")
            if older == len(items):
                break  # newest first: everything further back is older
            start += len(items)
            time.sleep(1.0)
    return posts
