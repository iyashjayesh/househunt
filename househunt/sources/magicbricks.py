"""MagicBricks rental search pages (checked 2026-12-21).

Each search page embeds its 30 listings as JSON in window.SERVER_PRELOADED_STATE_.
Every listing says whether an Owner or an Agent posted it; Agent and Builder
listings are passed on as brokers so they land in the excluded table.

Not verified, and flagged on every lead:
- the listing link: MagicBricks serves scripts a "down for maintenance" page on
  detail pages, and the browser check was not possible, so the link format
  (/propertyDetails/<slug>&id=<hex id>) could not be opened to confirm it;
- the deposit: taken from the field "bookingAmtExact" (booking amount), which
  looks like a security deposit (1-3x rent) but MagicBricks does not label it.
"""

from __future__ import annotations

import datetime as dt
import json
import time
from collections import Counter

import httpx

from ..log import log
from ..parse import _furnishing
from ..models import RawPost

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_MARK = "window.SERVER_PRELOADED_STATE_"


def _listings(html: str) -> list[dict] | None:
    i = html.find(_MARK)
    if i < 0:
        return None
    try:
        state, _ = json.JSONDecoder().raw_decode(html[html.find("{", i):])
    except ValueError:
        return None
    return state.get("searchResult")


def _iso(utc: str | None) -> str:
    if not utc:
        return ""
    try:
        d = dt.datetime.fromisoformat(utc.replace("Z", "+00:00"))
    except ValueError:
        return ""
    return d.astimezone(IST).isoformat(timespec="minutes")


def fetch(slugs: list[str], max_pages: int, max_age_days: int, deadline: float) -> list[RawPost]:
    cutoff = dt.datetime.now(IST) - dt.timedelta(days=max_age_days)
    posts: list[RawPost] = []
    with httpx.Client(headers={"User-Agent": UA}, timeout=40, follow_redirects=True) as client:
        for slug in slugs:
            for page in range(1, max_pages + 1):
                if time.time() > deadline:
                    log("magicbricks", "time budget used up, stopping", error=True)
                    return posts
                url = f"https://www.magicbricks.com/flats-for-rent-in-{slug}-bangalore-pppfr"
                try:
                    r = client.get(url, params={"page": page} if page > 1 else None)
                    if r.status_code == 404 and page > 1:
                        break  # past the last page of results
                    r.raise_for_status()
                except httpx.HTTPError as e:
                    log("magicbricks", f"FAILED {slug} page {page}: {e}", error=True)
                    break
                rows = _listings(r.text)
                if rows is None:
                    log("magicbricks", f"FAILED {slug} page {page}: listing data not found in the page "
                                       "(blocked, or the page layout changed)", error=True)
                    break
                if not rows:
                    break
                # A pin shared by several listings on one page is the area's centre, not the flat.
                pins = Counter((x.get("pmtLat"), x.get("pmtLong")) for x in rows)
                owners = fresh = 0
                for x in rows:
                    lat, lon = x.get("pmtLat"), x.get("pmtLong")
                    if not lat or not lon or abs(lat - 12.95) > 0.5 or abs(lon - 77.6) > 0.5:
                        lat = lon = None  # missing or outside Bangalore: use the area name instead
                    shared_pin = lat is not None and pins[(lat, lon)] >= 3
                    posted = _iso(x.get("postDateT"))
                    if posted and dt.datetime.fromisoformat(posted) < cutoff:
                        continue
                    fresh += 1
                    user = (x.get("userType") or "").lower()
                    owners += user == "owner"
                    bhk = x.get("bedroomD")
                    poss = x.get("possStatusD") or ""
                    if poss.lower().startswith("select"):  # "Select Date": the owner left it empty
                        poss = ""
                    posts.append(RawPost(
                        source="magicbricks",
                        url="https://www.magicbricks.com/propertyDetails/" + x["url"] if x.get("url") else url,
                        text=f"{(x.get('propertyTitle') or '').strip()}. {x.get('lmtDName') or ''}. "
                             f"Posted by: {x.get('userType')}. Tenants: {x.get('tenantsPreference') or '?'}",
                        author=x.get("oname") or "",
                        posted_at=posted,
                        where=f"MagicBricks search: {slug} page {page}",
                        structured={
                            "bhk": int(bhk) if bhk and bhk.isdigit() else None,
                            "rent": x.get("price"),
                            "deposit": x.get("bookingAmtExact"),
                            "furnishing": _furnishing(x.get("furnishedD") or ""),
                            "available_from": "immediately" if poss.lower().startswith("immediate") else poss,
                            "lat": lat,
                            "lon": lon,
                            "approx_location": shared_pin,
                            "locality": x.get("lmtDName") or "",
                            "address": ", ".join(p for p in (
                                x.get("prjname") or "",
                                "near " + x["landmark"].split(",")[0] if x.get("landmark") else "",
                            ) if p),
                            "poster_type": "owner" if user == "owner" else "broker",
                            "kind": "listing",
                            "unverified": ["MagicBricks link not opened to check",
                                           "deposit is MagicBricks 'booking amount'; check it is the security deposit"],
                        },
                    ))
                log("magicbricks", f"{slug} page {page}: {len(rows)} listings, {fresh} recent, {owners} by owners")
                if fresh == 0:
                    break
                time.sleep(1.5)
    return posts
