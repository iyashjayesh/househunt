"""Ghosla (findghosla.com) area pages. Checked 2026-12-22; robots.txt allows these pages.

Each "1/2 BHK flats for rent in <area>" page renders its first ~24 listing cards in the
HTML: title, furnishing, who posted it (Owner / Tenant / ...), where it was posted
("on Ghosla" or a relayed group), monthly rent and the poster's description. Later cards
load in the browser only, so each run reads the first page per area; repeated runs catch
new ones. Cards carry no date, and phone numbers are not public.
"""

from __future__ import annotations

import html
import re
import time

import httpx

from ..log import log
from ..models import RawPost
from ..parse import _furnishing
from ._web import client, to_int

BASE = "https://findghosla.com"
_CARD = re.compile(
    r'<h3[^>]*>\s*<a href="(/[^"]+)"[^>]*>([^<]*)</a>\s*</h3>\s*<div[^>]*>([^<]*)</div>\s*'
    r'<div[^>]*>([^<]*)</div>\s*(?:<p[^>]*>([^<]*)</p>)?', re.S)
_POSTER = {"owner": "owner", "tenant": "outgoing_tenant", "broker": "broker", "agent": "broker"}


def fetch(areas: list[str], pages: list[str], deadline: float) -> list[RawPost]:
    posts: list[RawPost] = []
    seen: set[str] = set()
    with client() as c:
        for area in areas:
            for pat in pages:
                if time.time() > deadline:
                    log("ghosla", "time budget used up, stopping", error=True)
                    return posts
                url = f"{BASE}/{pat.format(area=area)}"
                try:
                    r = c.get(url)
                    r.raise_for_status()
                except httpx.HTTPError as e:
                    log("ghosla", f"FAILED {url}: {e}", error=True)
                    continue
                cards = _CARD.findall(r.text)
                if not cards:
                    log("ghosla", f"FAILED {url}: no listing cards found (layout changed?)", error=True)
                    continue
                new = 0
                for href, title, meta, price, desc in cards:
                    link = BASE + href
                    if link in seen:
                        continue
                    seen.add(link)
                    new += 1
                    title, meta, desc = (html.unescape(x).strip() for x in (title, meta, desc))
                    parts = [p.strip() for p in meta.split("·")]
                    who = next((_POSTER[k] for p in parts for k in _POSTER if k in p.lower()), "")
                    via = next((p for p in parts if p.lower().startswith("on ")), "")
                    relayed = bool(via) and via.lower() != "on ghosla"
                    is_room = title.lower().startswith("room")
                    bhk = re.match(r"(\d)\s*BHK", title, re.I)
                    posts.append(RawPost(
                        source="ghosla",
                        url=link,
                        text=f"{title}\n{desc}",
                        where=f"Ghosla: {area}" + (f" ({via})" if via else ""),
                        relay=relayed,
                        structured={
                            "bhk": int(bhk.group(1)) if bhk and not is_room else None,
                            "rent": to_int(re.sub(r"[^\d]", "", price)),
                            "furnishing": _furnishing(meta),
                            "locality": title.split(",", 1)[1].strip() if "," in title else area.replace("-", " ").title(),
                            "kind": "room" if is_room else "listing",
                            # Ghosla tags nearly every native listing "Tenant" (studios and 1RKs too),
                            # so the tag is not used as an owner/tenant signal.
                            "unverified": [
                                f"Ghosla tag '{who or 'none'}' is not a reliable owner/tenant signal" + (f"; relayed {via}" if relayed else ""),
                                "Ghosla cards carry no date: check the listing is still live",
                            ],
                        },
                    ))
                log("ghosla", f"{pat.format(area=area)}: {len(cards)} cards, {new} new")
                time.sleep(1.0)
    return posts
