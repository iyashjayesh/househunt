"""FlatX (flatx.co), a Bengaluru no-brokerage rental marketplace founded 2025. Checked 2026-12-21.

robots.txt allows crawling (it disallows /api/ and account pages, which are not used).
The public sitemap lists every listing URL with a last-modified time; URLs encode the
locality and type (e.g. /rent/bengaluru/hsr-layout/1bhk-flat-hsr-layout-9266834).
Each listing page carries schema.org JSON-LD: rent, bedrooms, date posted / modified,
availability and locality. Deposit, furnishing, poster type and phone are not in the
public page (the browse pages render in the browser only, and contact needs the app).
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time

import httpx

from ..log import log
from ..models import RawPost

BASE = "https://www.flatx.co"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_URL = re.compile(r"<url>\s*<loc>([^<]+)</loc>\s*(?:<lastmod>([^<]+)</lastmod>)?")
_LD = re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S)


def _sitemap_urls(client: httpx.Client) -> list[tuple[str, str]]:
    r = client.get(f"{BASE}/sitemap.xml")
    r.raise_for_status()
    out: list[tuple[str, str]] = []
    for sub in re.findall(r"<loc>([^<]+)</loc>", r.text):
        s = client.get(sub)
        s.raise_for_status()
        out += _URL.findall(s.text)
        time.sleep(0.5)
    return out


def fetch(locality_re: str, max_age_days: int, deadline: float, max_listings: int = 250) -> list[RawPost]:
    cutoff = (dt.datetime.now(IST) - dt.timedelta(days=max_age_days)).strftime("%Y-%m-%d")
    want = re.compile(rf"/rent/bengaluru/({locality_re})/[12]bhk-flat-")
    posts: list[RawPost] = []
    with httpx.Client(headers={"User-Agent": UA}, timeout=40, follow_redirects=True) as client:
        try:
            urls = _sitemap_urls(client)
        except httpx.HTTPError as e:
            log("flatx", f"FAILED reading sitemap: {e}", error=True)
            return posts
        cand = [(u, m) for u, m in urls if want.search(u) and (m or "9999") >= cutoff]
        cand.sort(key=lambda x: x[1] or "", reverse=True)
        log("flatx", f"sitemap: {len(urls)} URLs, {len(cand)} nearby 1-2BHK flats updated in the last {max_age_days} days")
        if len(cand) > max_listings:
            log("flatx", f"only reading the newest {max_listings} of {len(cand)}", error=True)
            cand = cand[:max_listings]
        gone = failed = 0
        for url, _ in cand:
            if time.time() > deadline:
                log("flatx", f"time budget used up after {len(posts)} listings", error=True)
                break
            try:
                r = client.get(url)
                if r.status_code == 404:
                    gone += 1
                    continue
                r.raise_for_status()
                blocks = [json.loads(b) for b in _LD.findall(r.text)]
            except (httpx.HTTPError, ValueError) as e:
                failed += 1
                log("flatx", f"FAILED {url}: {e}", error=True)
                continue
            listing = next((b for b in blocks if b.get("@type") == "RealEstateListing"), None)
            apt = next((b for b in blocks if b.get("@type") == "Apartment"), {})
            if not listing:
                failed += 1
                log("flatx", f"FAILED {url}: no listing data in page (layout changed?)", error=True)
                continue
            offer = listing.get("offers") or {}
            if "InStock" not in (offer.get("availability") or ""):
                gone += 1
                continue
            try:
                rent = int(float(offer.get("price") or 0)) or None
            except ValueError:
                rent = None
            posted, modified = (listing.get("datePosted") or "")[:10], (listing.get("dateModified") or "")[:10]
            addr = apt.get("address") or {}
            loc = addr.get("addressLocality") or ""
            posts.append(RawPost(
                source="flatx",
                url=url,
                text=f"{listing.get('name', '')}\n{listing.get('description', '')}\n{apt.get('name', '')}",
                author="",
                posted_at=modified or posted,
                where="FlatX",
                relay=True,
                structured={
                    "bhk": apt.get("numberOfBedrooms"),
                    "rent": rent,
                    "locality": f"{loc} {addr.get('streetAddress', '')}".strip(),
                    "kind": "listing",
                    "unverified": [
                        f"first posted {posted}; date shown is FlatX's last update" if posted and posted != modified else "",
                        "deposit, furnishing and owner/tenant not in FlatX's public page: open the listing",
                    ],
                },
            ))
            time.sleep(1.0)
        log("flatx", f"read {len(posts)} live listings ({gone} let out or removed, {failed} failed)")
    for p in posts:
        p.structured["unverified"] = [f for f in p.structured["unverified"] if f]
    return posts
