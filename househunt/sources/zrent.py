"""ZRent (zrent.in), a Bangalore no-brokerage site where owners list directly ("Verified
owner" badge). Checked 2026-12-22; robots.txt allows property pages (it disallows only
/api/ account endpoints, which are not used) and lists the sitemap.

The sitemap lists every property page (/property/ZR-<n>/); ids grow over time, so pages
are read newest first until listings get older than max_age_days. Each page carries
schema.org JSON-LD (name, description, rent, bedrooms, locality, date posted); deposit,
furnishing and the owner badge come from the page text. Calling the owner needs a
ZRent login, so only the link is kept.
"""

from __future__ import annotations

import re
import time

import httpx

from ..log import log
from ..models import RawPost
from ..parse import _furnishing
from ._web import client, iso_ist, ld_blocks, ld_first, older_than, sitemap, text, to_int

BASE = "https://zrent.in"


def fetch(max_age_days: int, deadline: float, max_listings: int = 200) -> list[RawPost]:
    posts: list[RawPost] = []
    with client() as c:
        try:
            urls = [u for u, _ in sitemap(c, f"{BASE}/sitemap.xml") if "/property/ZR-" in u]
        except httpx.HTTPError as e:
            log("zrent", f"FAILED reading sitemap: {e}", error=True)
            return posts
        urls.sort(key=lambda u: int(re.search(r"ZR-(\d+)", u).group(1)), reverse=True)
        log("zrent", f"sitemap: {len(urls)} property pages")
        old_streak = gone = failed = read = 0
        for url in urls[:max_listings]:
            if time.time() > deadline:
                log("zrent", f"time budget used up after {read} pages", error=True)
                break
            if old_streak >= 10:  # ids are roughly chronological: ten old ones in a row means we are past the window
                break
            read += 1
            try:
                r = c.get(url)
                if r.status_code in (404, 410):
                    gone += 1
                    continue
                r.raise_for_status()
            except httpx.HTTPError as e:
                failed += 1
                log("zrent", f"FAILED {url}: {e}", error=True)
                continue
            listing = ld_first(ld_blocks(r.text), "RealEstateListing")
            if not listing:
                failed += 1
                log("zrent", f"FAILED {url}: no listing data in page (layout changed?)", error=True)
                continue
            posted = iso_ist(listing.get("datePosted"))
            if older_than(posted, max_age_days):
                old_streak += 1
                continue
            old_streak = 0
            apt = listing.get("mainEntity") or {}
            offer = listing.get("offers") or {}
            price = (offer.get("priceSpecification") or {}).get("price") or offer.get("price")
            page = text(r.text)
            dep = re.search(r"₹\s?([\d,]+)\s*Deposit", page)
            furn = re.search(r"Furnishing\s+(Fully Furnished|Semi[- ]Furnished|Furnished|Unfurnished)", page, re.I)
            verified = "verified owner" in page.lower()
            posts.append(RawPost(
                source="zrent",
                url=url,
                text=f"{listing.get('name', '')}\n{listing.get('description', '')}",
                posted_at=posted,
                where="ZRent",
                structured={
                    "bhk": to_int(apt.get("numberOfBedrooms")),
                    "rent": to_int(price),
                    "deposit": dep.group(1).replace(",", "") if dep else "",
                    "furnishing": _furnishing(furn.group(1) if furn else listing.get("name", "")),
                    "locality": (apt.get("containedInPlace") or {}).get("name", ""),
                    "kind": "listing",
                    **({"poster_type": "owner"} if verified else {}),
                    "unverified": [
                        "'Verified owner' is ZRent's badge" if verified else "owner vs broker not shown by ZRent",
                        "owner's phone needs a ZRent login",
                    ],
                },
            ))
            time.sleep(1.0)
        log("zrent", f"read {read} pages: {len(posts)} posted in the last {max_age_days} days ({gone} removed, {failed} failed)")
    return posts
