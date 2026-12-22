"""FindMyRoom (findmyroom.in) "entire house" pages. Checked 2026-12-21; no robots.txt.

Each area page embeds its newest 10 whole-flat listings as Next.js page data
(__NEXT_DATA__ -> props.pageProps.initialListings) with rent, deposit, BHK,
furnishing, available-from, coordinates, created date and the poster's description.
Later pages load through an internal endpoint that is not used here, so each run reads
the newest 10 per area; repeated runs catch new ones. Phone numbers are not public.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time

import httpx

from ..log import log
from ..models import RawPost
from ..parse import _furnishing

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_NEXT = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def _iso(utc: str | None) -> str:
    try:
        return dt.datetime.fromisoformat((utc or "").replace("Z", "+00:00")).astimezone(IST).isoformat(timespec="minutes")
    except ValueError:
        return ""


def fetch(areas: list[str], max_age_days: int, deadline: float) -> list[RawPost]:
    cutoff = dt.datetime.now(IST) - dt.timedelta(days=max_age_days)
    posts: list[RawPost] = []
    with httpx.Client(headers={"User-Agent": UA}, timeout=40, follow_redirects=True) as client:
        for area in areas:
            if time.time() > deadline:
                log("findmyroom", "time budget used up, stopping", error=True)
                break
            url = f"https://findmyroom.in/entire-house/bangalore/{area}"
            try:
                r = client.get(url)
                r.raise_for_status()
                m = _NEXT.search(r.text)
                il = json.loads(m.group(1))["props"]["pageProps"]["initialListings"] if m else None
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
                log("findmyroom", f"FAILED area '{area}': {e}", error=True)
                continue
            if il is None:
                log("findmyroom", f"FAILED area '{area}': listing data not found in the page (layout changed?)", error=True)
                continue
            kept = 0
            for x in il.get("listings") or []:
                if x.get("postingFor") != "full-house":
                    continue
                posted = _iso(x.get("createdAt"))
                if posted and dt.datetime.fromisoformat(posted) < cutoff:
                    continue
                kept += 1
                price = x.get("price") or {}
                coords = (x.get("geo") or {}).get("coordinates") or [None, None]
                bhk = re.match(r"(\d)", x.get("bhkType") or "")
                loc = x.get("location") if isinstance(x.get("location"), str) else ""
                posts.append(RawPost(
                    source="findmyroom",
                    url="https://findmyroom.in/property/" + x["endpoint"] if x.get("endpoint") else url,
                    text=f"{x.get('heading') or ''}\n{x.get('description') or ''}".strip(),
                    author="",
                    posted_at=posted,
                    where=f"FindMyRoom entire-house: {area}",
                    structured={
                        "bhk": int(bhk.group(1)) if bhk else None,
                        "rent": price.get("rent"),
                        "deposit": price.get("securityDeposit"),
                        "furnishing": _furnishing(x.get("furnishing") or ""),
                        "available_from": (x.get("availableFrom") or "")[:10],
                        "lat": coords[1], "lon": coords[0],
                        "locality": loc or (x.get("endpoint") or "").split("-in-")[-1].replace("-", " ").title(),
                        "kind": "listing",
                        "unverified": ["owner vs broker not stated by FindMyRoom: read the description"],
                    },
                ))
            log("findmyroom", f"area '{area}': {kept} recent whole flats on page 1 (site says {il.get('count')} in area)")
            time.sleep(1.0)
    return posts
