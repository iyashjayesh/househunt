"""NoBroker: owner-only rental site with a JSON search API (checked Dec 2026).

The API returns rent, deposit, furnishing, available-from, coordinates and the
owner's name. Owner phone numbers are not in it: NoBroker shows them only to
logged-in users with a plan, so leads from here have no contact.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import time

import httpx

from ..log import log
from ..models import RawPost

API = "https://www.nobroker.in/api/v3/multi/property/RENT/filter"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

_FURNISH = {"FULLY_FURNISHED": "fully furnished", "SEMI_FURNISHED": "semi furnished", "NOT_FURNISHED": "unfurnished"}


def _ms_to_iso(ms: int | None) -> str:
    if not ms:
        return ""
    return dt.datetime.fromtimestamp(ms / 1000, IST).isoformat(timespec="minutes")


def fetch(areas: list[dict], max_pages: int, max_age_days: int, deadline: float,
          rent_range: tuple[int, int] | None = None) -> list[RawPost]:
    posts: list[RawPost] = []
    cutoff_ms = (time.time() - max_age_days * 86400) * 1000
    with httpx.Client(headers={"User-Agent": UA, "Accept": "application/json"}, timeout=30) as client:
        for area in areas:
            sp = base64.b64encode(json.dumps([{
                "lat": area["lat"], "lon": area["lon"], "placeId": "", "placeName": area["name"],
            }]).encode()).decode()
            for page in range(1, max_pages + 1):
                if time.time() > deadline:
                    log("nobroker", "time budget used up, stopping")
                    return posts
                params = {
                    "pageNo": page, "searchParam": sp, "radius": str(area.get("radius_km", 2.0)),
                    "type": "BHK1,BHK2", "city": "bangalore", "sharedAccomodation": 0,
                    "orderBy": "lastUpdateDate,desc",
                }
                if rent_range:  # server-side filter, checked: every result falls in the range
                    params["rent"] = f"{rent_range[0]},{rent_range[1]}"
                try:
                    r = client.get(API, params=params)
                    r.raise_for_status()
                    body = r.json()
                except (httpx.HTTPError, ValueError) as e:
                    log("nobroker", f"FAILED {area['name']} page {page}: {e}", error=True)
                    break
                rows = body.get("data") or []
                if not rows:
                    break
                fresh = 0
                for x in rows:
                    if (x.get("lastUpdateDate") or 0) < cutoff_ms:
                        continue
                    fresh += 1
                    url = "https://www.nobroker.in" + x["detailUrl"] if x.get("detailUrl") else x.get("shortUrl", "")
                    title = x.get("propertyTitle", "")
                    # Lease (one lump sum, no monthly rent): NoBroker puts the lump sum in "rent".
                    lease = bool(x.get("forLease")) or "for-lease" in url
                    posts.append(RawPost(
                        source="nobroker",
                        url=url,
                        text=f"{title}. {x.get('locality', '')}. {x.get('street') or ''}".strip(),
                        author=(x.get("ownerName") or "").title(),
                        posted_at=_ms_to_iso(x.get("lastUpdateDate")),
                        where=f"NoBroker search: {area['name']} ({area.get('radius_km', 2.0)} km)",
                        structured={
                            "bhk": {"BHK1": 1, "BHK2": 2}.get(x.get("type")),
                            "rent": None if lease else x.get("rent"),
                            "deposit": max(x.get("rent") or 0, x.get("deposit") or 0) if lease else x.get("deposit"),
                            "deal": "lease" if lease else "rent",
                            "furnishing": _FURNISH.get(x.get("furnishing"), (x.get("furnishing") or "").lower()),
                            "available_from": _ms_to_iso(x.get("availableFrom"))[:10],
                            "lat": x.get("latitude"),
                            "lon": x.get("longitude"),
                            "locality": x.get("locality", ""),
                            "address": (x.get("address") or x.get("street") or "").replace(", bangalore", "").strip(" ,"),
                            # NoBroker only accepts listings from owners.
                            "poster_type": "owner",
                            "kind": "listing",
                            "nobroker_id": x.get("id"),
                            "tenant_type": x.get("leaseType"),
                        },
                    ))
                log("nobroker", f"{area['name']} page {page}: {len(rows)} listings, {fresh} updated in last {max_age_days} days")
                if fresh == 0:
                    break  # sorted newest first, so later pages are older
                time.sleep(1.0)
    return posts
