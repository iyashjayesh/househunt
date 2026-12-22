"""FlatsDaily (flatsdaily.com), which collects rental posts from WhatsApp/Facebook groups.
Checked 2026-12-22; robots.txt allows listing pages for ordinary clients (it blocks
AI-training crawlers and /api/, neither used here).

The listings sitemap gives every listing URL with a last-modified time; the slug says
whether it is a whole flat ("1-bhk-in-hsr-layout") or a room ("private-room-in-..."). Each
listing has a plain-text version at <url>.md with rent, deposit, locality, furnishing,
available-from and posted date. The poster's own words and contact need a FlatsDaily
login and are not read. Posts are relayed from groups, so owner claims are second-hand.
"""

from __future__ import annotations

import datetime as dt
import re
import time

import httpx

from ..log import log
from ..models import RawPost
from ..parse import _furnishing
from ._web import IST, client, sitemap, to_int

BASE = "https://flatsdaily.com"
_FIELD = re.compile(r"^- ([A-Za-z ]+): (.+)$", re.M)


def _date(s: str) -> str:
    s = re.sub(r"(\d)(st|nd|rd|th)", r"\1", s or "").strip()
    try:
        return dt.datetime.strptime(s, "%d %B %Y").date().isoformat()
    except ValueError:
        return ""


def _section(md: str, name: str) -> str:
    m = re.search(rf"^## {name}\n+(.*?)(?=^## |\Z)", md, re.M | re.S)
    return m.group(1).strip() if m else ""


def fetch(locality_re: str, max_age_days: int, deadline: float, max_listings: int = 250) -> list[RawPost]:
    cutoff = (dt.datetime.now(IST) - dt.timedelta(days=max_age_days)).strftime("%Y-%m-%d")
    want = re.compile(rf"/listing/\d+-([12])-bhk-in-({locality_re})$")
    posts: list[RawPost] = []
    with client() as c:
        try:
            urls = sitemap(c, f"{BASE}/sitemap.xml")
        except httpx.HTTPError as e:
            log("flatsdaily", f"FAILED reading sitemap: {e}", error=True)
            return posts
        cand = [(u, m) for u, m in urls if want.search(u) and (m or "9999") >= cutoff]
        cand.sort(key=lambda x: x[1] or "", reverse=True)
        log("flatsdaily", f"sitemap: {len(urls)} URLs, {len(cand)} nearby whole 1-2BHK flats updated in the last {max_age_days} days")
        if len(cand) > max_listings:
            log("flatsdaily", f"only reading the newest {max_listings} of {len(cand)}", error=True)
            cand = cand[:max_listings]
        gone = failed = 0
        for url, _ in cand:
            if time.time() > deadline:
                log("flatsdaily", f"time budget used up after {len(posts)} listings", error=True)
                break
            try:
                r = c.get(url + ".md")
                if r.status_code in (404, 410):
                    gone += 1
                    continue
                r.raise_for_status()
            except httpx.HTTPError as e:
                failed += 1
                log("flatsdaily", f"FAILED {url}: {e}", error=True)
                continue
            md = r.text
            f = {k.strip().lower(): v.strip() for k, v in _FIELD.findall(_section(md, "Details"))}
            if not f:
                failed += 1
                log("flatsdaily", f"FAILED {url}: no details block (layout changed?)", error=True)
                continue
            title = (re.match(r"# (.+)", md) or [None, ""])[1]
            posted, seen = _date(f.get("posted", "")), _date(f.get("last seen in the group", ""))
            bhk = re.match(r"(\d)", f.get("type", ""))
            posts.append(RawPost(
                source="flatsdaily",
                url=url,
                text=f"{title}\n{_section(md, 'Summary')}\n{_section(md, 'Features')}",
                posted_at=posted,
                where="FlatsDaily (relayed from rental groups)",
                relay=True,
                structured={
                    "bhk": int(bhk.group(1)) if bhk else None,
                    "rent": to_int(re.sub(r"[^\d]", "", f.get("rent", ""))),
                    "deposit": re.sub(r"[^\d]", "", f.get("deposit", "")) or "",
                    "furnishing": _furnishing(f.get("furnishing", "")),
                    "available_from": f.get("available from", ""),
                    "locality": f.get("locality", "").split(",")[0],
                    "kind": "listing",
                    "unverified": [
                        f"last seen in the group {seen}" if seen and seen != posted else "",
                        "poster's own words and contact need a FlatsDaily login",
                    ],
                },
            ))
            time.sleep(1.0)
        log("flatsdaily", f"read {len(posts)} listings ({gone} removed, {failed} failed)")
    for p in posts:
        p.structured["unverified"] = [x for x in p.structured["unverified"] if x]
    return posts
