"""Five smaller rental sites, each read from public pages. Checked 2026-12-22.

- Flashmates (flashmates.tech): owner/agent-labelled listings; the Bangalore apartments page
  embeds its newest 12 as Next.js page data. Few listings, many above budget.
- Ghar4Rent (ghar4.rent): collects public posts from groups. robots.txt disallows
  /listing/ pages for crawlers, so only its /areas/ pages are read; listing links are
  stored for you to open, never fetched.
- WeRentt (werentt.com): a rental company (it calls itself a real-estate agent, "zero
  brokerage"). The sitemap's property URLs carry furnishing, BHK, area and rent, so no
  listing page is fetched. The sitemap has no dates and may keep let-out flats.
- MakeMyStay (makemystay.ai): a stays/PG operator that also lists flats; area pages list
  properties and each property page has JSON-LD with rent and BHK.
- EasyHouseHunt (easyhousehunt.com): owner-direct listings; the sitemap lists every listing
  page (/l/...), each with JSON-LD.
"""

from __future__ import annotations

import html
import re
import time

import httpx

from ..log import log
from ..models import RawPost
from ..parse import _furnishing
from ._web import client, iso_ist, ld_blocks, ld_first, next_data, sitemap, text, to_int


def _get(c: httpx.Client, src: str, url: str) -> str | None:
    try:
        r = c.get(url)
        r.raise_for_status()
        return r.text
    except httpx.HTTPError as e:
        log(src, f"FAILED {url}: {e}", error=True)
        return None


def fetch_flashmates(deadline: float) -> list[RawPost]:
    base = "https://flashmates.tech"
    posts: list[RawPost] = []
    with client() as c:
        page = _get(c, "flashmates", f"{base}/city/bangalore/apartments")
        pp = next_data(page or "") or {}
        items = pp.get("initialListings")
        if items is None:
            if page:
                log("flashmates", "FAILED: listing data not found in the page (layout changed?)", error=True)
            return posts
        for x in items:
            if x.get("listingType") != "rent":
                continue
            agent = x.get("agentListing")
            posts.append(RawPost(
                source="flashmates",
                url=base + x.get("detailHref", ""),
                text=f"{x.get('title', '')}\n{x.get('description', '')}",
                posted_at=iso_ist(x.get("postedAt")),
                where="Flashmates Bangalore apartments",
                structured={
                    "bhk": to_int(x.get("bedrooms")),
                    "rent": to_int(x.get("monthlyRent")),
                    "locality": x.get("area", ""),
                    "furnishing": _furnishing(f"{x.get('title', '')} {x.get('description', '')}"),
                    "kind": "listing",
                    **({"poster_type": "broker" if agent else "owner"} if agent is not None else {}),
                    "unverified": ["owner/agent is Flashmates' label"],
                },
            ))
        log("flashmates", f"{len(posts)} rent listings on the page (site says {pp.get('initialListingCount')} in Bangalore)")
    return posts


_G4_LINK = re.compile(r'href="/listing/([a-z0-9-]+)"')


def fetch_ghar4rent(areas: list[str], deadline: float) -> list[RawPost]:
    base = "https://www.ghar4.rent"
    posts: list[RawPost] = []
    seen: set[str] = set()
    with client() as c:
        for area in areas:
            if time.time() > deadline:
                log("ghar4rent", "time budget used up, stopping", error=True)
                break
            page = _get(c, "ghar4rent", f"{base}/areas/{area}")
            if page is None:
                continue
            cards = [a for a in re.findall(r"<article.*?</article>", page, re.S) if _G4_LINK.search(a)]
            if not cards:
                log("ghar4rent", f"FAILED area '{area}': no listing cards (layout changed?)", error=True)
                continue
            new = 0
            for a in cards:
                slug = _G4_LINK.search(a).group(1)
                if slug in seen:
                    continue
                seen.add(slug)
                m = re.match(r"(\d)-bhk-flat-(.+)-bengaluru-\d+$", slug)
                if not m:  # rooms, 1 RK and other cities
                    continue
                new += 1
                label = html.unescape((re.search(r'aria-label="([^"]+)"', a[a.find("/listing/"):]) or [None, ""])[1])
                where_in = re.search(r" in (.+)$", label)
                desc = re.search(r"data-nosnippet[^>]*>\s*<p[^>]*>(.*?)</p>", a, re.S)
                price = re.search(r"₹\s?([\d,]+)", label) or re.search(r"₹\s?([\d,]+)", a)
                when = re.search(r'dateTime="([^"]+)"', a)
                card = text(a)
                posts.append(RawPost(
                    source="ghar4rent",
                    url=f"{base}/listing/{slug}",
                    text=f"{label}\n{text(desc.group(1)) if desc else ''}",
                    posted_at=iso_ist(when.group(1)) if when else "",
                    where=f"Ghar4Rent: {area} (relayed from public groups)",
                    relay=True,
                    structured={
                        "bhk": int(m.group(1)),
                        "rent": to_int(price.group(1)) if price else None,
                        "furnishing": _furnishing(card),
                        "locality": where_in.group(1) if where_in else m.group(2).replace("-", " ").title(),
                        "kind": "listing",
                        "unverified": [
                            "collected by Ghar4Rent from public posts: open the listing for the poster",
                            *(["Ghar4Rent says it may be taken"] if "may be taken" in card else []),
                        ],
                    },
                ))
            log("ghar4rent", f"area '{area}': {len(cards)} cards, {new} new whole 1-2BHK flats")
            time.sleep(1.0)
    return posts


_WR = re.compile(r"/property/(fully-furnished|semi-furnished|unfurnished)-(\d)-bhk-[a-z-]*?for-rent-in-(.+?)-(\d+)-(\d{3})-month-(.+)-\d+$")


def fetch_werentt(locality_re: str, deadline: float) -> list[RawPost]:
    posts: list[RawPost] = []
    near = re.compile(rf"^({locality_re})$")
    with client() as c:
        try:
            urls = sitemap(c, "https://www.werentt.com/sitemap.xml")
        except httpx.HTTPError as e:
            log("werentt", f"FAILED reading sitemap: {e}", error=True)
            return posts
        props = 0
        for url, _ in urls:
            m = _WR.search(url)
            if not m:
                continue
            props += 1
            furn, bhk, area, th, hu, name = m.groups()
            if not near.match(area):
                continue
            posts.append(RawPost(
                source="werentt",
                url=url,
                text=f"{furn.replace('-', ' ')} {bhk} BHK for rent in {area.replace('-', ' ')}, {name.replace('-', ' ').title()}",
                where="WeRentt (rental company)",
                structured={
                    "bhk": int(bhk),
                    "rent": int(th + hu),
                    "furnishing": _furnishing(furn),
                    "locality": area.replace("-", " ").title(),
                    "kind": "listing",
                    "unverified": [
                        "listed by WeRentt, a rental company, not an owner",
                        "WeRentt's sitemap has no dates and may still list let-out flats",
                    ],
                },
            ))
        log("werentt", f"sitemap: {props} property URLs, {len(posts)} nearby 1-2BHK")
    return posts


def fetch_makemystay(areas: list[str], deadline: float) -> list[RawPost]:
    base = "https://makemystay.ai"
    posts: list[RawPost] = []
    with client() as c:
        props: list[str] = []
        for area in areas:
            for bhk in ("1BHK", "2BHK"):
                page = _get(c, "makemystay", f"{base}/rent/{area}?type={bhk}")
                il = ld_first(ld_blocks(page or ""), "ItemList")
                if page and il is None:
                    log("makemystay", f"FAILED {area} {bhk}: no listing data (layout changed?)", error=True)
                for e in (il or {}).get("itemListElement", []):
                    u = (e.get("item") or {}).get("url")
                    if u and u not in props:
                        props.append(u)
                time.sleep(1.0)
        for url in props:
            if time.time() > deadline:
                log("makemystay", f"time budget used up after {len(posts)} properties", error=True)
                break
            page = _get(c, "makemystay", url)
            p = ld_first(ld_blocks(page or ""), "Apartment", "Accommodation", "Product")
            if not p:
                if page:
                    log("makemystay", f"FAILED {url}: no property data (layout changed?)", error=True)
                continue
            rent = re.search(r"₹\s?([\d,]+)\s*/\s*month", p.get("name", ""))
            bhk = re.match(r"(\d)", p.get("category", ""))
            checked = re.search(r"Verified by our team on ([0-9A-Za-z ]+?\d{4})", text(page))
            posts.append(RawPost(
                source="makemystay",
                url=url,
                text=f"{p.get('name', '')}\n{p.get('description', '')}",
                where="MakeMyStay (stays operator)",
                structured={
                    "bhk": int(bhk.group(1)) if bhk else None,
                    "rent": to_int(rent.group(1)) if rent else None,
                    "furnishing": _furnishing(p.get("description", "")),
                    "locality": (p.get("address") or {}).get("addressLocality", ""),
                    "kind": "listing",
                    "unverified": [
                        "listed by MakeMyStay, a stays operator, not an owner",
                        f"verified by MakeMyStay on {checked.group(1)}; no posted date" if checked else "no posted date",
                    ],
                },
            ))
            time.sleep(1.0)
        log("makemystay", f"{len(props)} properties found, {len(posts)} read")
    return posts


def fetch_easyhousehunt(deadline: float) -> list[RawPost]:
    posts: list[RawPost] = []
    with client() as c:
        try:
            urls = [u for u, _ in sitemap(c, "https://easyhousehunt.com/sitemap.xml") if "/l/" in u]
        except httpx.HTTPError as e:
            log("easyhousehunt", f"FAILED reading sitemap: {e}", error=True)
            return posts
        for url in urls:
            if time.time() > deadline:
                log("easyhousehunt", "time budget used up, stopping", error=True)
                break
            page = _get(c, "easyhousehunt", url)
            ls = ld_first(ld_blocks(page or ""), "RealEstateListing")
            if not ls:
                if page:
                    log("easyhousehunt", f"FAILED {url}: no listing data (layout changed?)", error=True)
                continue
            about = ls.get("about") or {}
            addr = about.get("address") or {}
            offer = ls.get("offers") or {}
            desc = ls.get("description", "")
            posts.append(RawPost(
                source="easyhousehunt",
                url=url,
                text=f"{ls.get('name', '')}\n{desc}",
                posted_at=iso_ist(ls.get("datePosted")),
                where="EasyHouseHunt",
                structured={
                    "bhk": to_int(about.get("numberOfRooms")),
                    "rent": to_int(offer.get("price")),
                    "furnishing": _furnishing(desc),
                    "locality": f"{addr.get('streetAddress', '')} {addr.get('addressLocality', '')}".strip(),
                    "kind": "other" if re.search(r"commercial|office|shop", ls.get("name", ""), re.I) else "listing",
                    **({"poster_type": "owner"} if "directly by the owner" in desc.lower() else {}),
                    "unverified": ["owner-direct is EasyHouseHunt's claim; contact is in their app"],
                },
            ))
            time.sleep(1.0)
        log("easyhousehunt", f"sitemap: {len(urls)} listings, {len(posts)} read")
    return posts
