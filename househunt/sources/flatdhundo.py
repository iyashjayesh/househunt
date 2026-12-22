"""FlatDhundo (flatdhundo.in): collects owner / outgoing-tenant posts from Facebook
groups and Reddit, merges duplicates, and shows them per area. Checked 2026-12-21.

Public endpoint (robots.txt allows it): /api/area-page?city=bangalore&area=<slug>&cursor=..
returns {html, nextCursor, hasMore, total}; each listing is an <article> card whose
data-* attributes carry kind (Full flat / Room in flat), rent, bhk, furnishing and post date.

Gated, and NOT accessed: the phone number (/api/contact/<id>) and the link to the original
Facebook / Reddit post (/api/original/<id>) need a Google login. Leads link to the
FlatDhundo listing page instead; the owner claim is FlatDhundo's, so leads are relay=True.
"""

from __future__ import annotations

import datetime as dt
import html
import re
import time

import httpx

from ..log import log
from ..models import RawPost

API = "https://www.flatdhundo.in/api/area-page"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_ART = re.compile(r"<article\b([^>]*)>(.*?)</article>", re.S)
_ATTR = re.compile(r"data-([a-z-]+)='([^']*)'")


def _card_text(inner: str) -> str:
    t = html.unescape(re.sub(r"<[^>]+>", "\n", inner))
    lines = [l.strip() for l in t.split("\n") if l.strip() and l.strip() not in ("‹", "›", "Call", "WhatsApp")]
    lines = [l for l in lines if not re.fullmatch(r"\d+ / \d+|FRESH|NEW|View original post|Message on Facebook", l)]
    return " · ".join(lines)


def fetch(areas: list[str], max_pages: int, max_age_days: int, deadline: float) -> list[RawPost]:
    cutoff = (dt.date.today() - dt.timedelta(days=max_age_days)).isoformat()
    posts: list[RawPost] = []
    with httpx.Client(headers={"User-Agent": UA}, timeout=40, follow_redirects=True) as client:
        for area in areas:
            cursor, pages, flats, total = None, 0, 0, "?"
            while pages < max_pages:
                if time.time() > deadline:
                    log("flatdhundo", "time budget used up, stopping", error=True)
                    return posts
                params = {"city": "bangalore", "area": area}
                if cursor:
                    params["cursor"] = cursor
                try:
                    r = client.get(API, params=params)
                    r.raise_for_status()
                    body = r.json()
                except (httpx.HTTPError, ValueError) as e:
                    log("flatdhundo", f"FAILED area '{area}' page {pages + 1}: {e}", error=True)
                    break
                pages += 1
                total = body.get("total", "?")
                cards = _ART.findall(body.get("html") or "")
                old = 0
                for attrs_s, inner in cards:
                    a = dict(_ATTR.findall(attrs_s))
                    if a.get("ds", "9999") < cutoff:
                        old += 1
                        continue
                    if a.get("kind") != "Full flat":
                        continue  # rooms in shared flats
                    m = re.search(r"href='(/listing/[^']+)'", inner)
                    if not m:
                        continue
                    flats += 1
                    bhk = re.match(r"(\d)", a.get("bhk", ""))
                    text = _card_text(inner)
                    via = re.search(r"Posted on (\w+) by ([^·]+)", text)
                    dep = re.search(r"Deposit:\s*₹([\d,]+)", text)
                    posts.append(RawPost(
                        source="flatdhundo",
                        url="https://www.flatdhundo.in" + m.group(1),
                        text=text,
                        author=f"{via.group(2).strip()} (on {via.group(1)})" if via else "",
                        posted_at=a.get("ds", ""),
                        where=f"FlatDhundo area: {area}",
                        relay=True,
                        structured={
                            "bhk": int(bhk.group(1)) if bhk else None,
                            "rent": int(a["rent"]) if a.get("rent", "").isdigit() else None,
                            "deposit": int(dep.group(1).replace(",", "")) if dep else None,
                            "furnishing": a.get("furn", "").lower().replace("-", " "),
                            "available_from": a.get("mv", ""),
                            "kind": "listing",
                            "unverified": ["phone and original post need a FlatDhundo login: open the listing"],
                        },
                    ))
                cursor = body.get("nextCursor")
                if not body.get("hasMore") or not cursor or (cards and old == len(cards)):
                    break
                time.sleep(1.0)
            log("flatdhundo", f"area '{area}': {pages} page(s), {flats} recent whole flats (area total {total})")
    return posts
