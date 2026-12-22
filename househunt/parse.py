"""Turn free-text posts into structured leads with heuristic rules.

Every value pulled from free text is a guess from regular expressions. The
pipeline flags what it could not find, so nothing here is presented as checked.
"""

from __future__ import annotations

import re

from . import geo
from .models import Lead, RawPost

_I = re.IGNORECASE

# ---------------------------------------------------------------- what kind of post
_ROOM_RE = re.compile(
    r"\b(flat\s?mates?|room\s?mates?|co-?living|paying guest|p\.?g\.?\s+(for|available|accommodation)|"
    r"single (room|occupancy)|private room|shared (room|flat|accommodation)|sharing basis|"
    r"room (available|for rent)|1\s?rk\b|one room in|1 room in|a room in|"
    r"looking for (a )?(male|female|girl|guy|boy)?\s*(flat\s?mate|room\s?mate|partner))",
    _I,
)
_SEEKER_RE = re.compile(
    r"\b(looking for|searching for|in search of|need|needed|require|requirement|wanted|want)\b[^.\n]{0,40}"
    r"\b(flat|house|apartment|home|accommodation|[12]\s?-?bhk|place to stay)",
    _I,
)
_OFFER_RE = re.compile(
    r"\b(available|for rent|to[- ]let|for lease|vacant|vacating|moving out|handover|hand over|take over|"
    r"replacement|up for rent|renting out|owner listing|on rent)\b",
    _I,
)
# A link to a website in the post: usually a listing platform, whose "owner" claim we can't check.
_SITE_RE = re.compile(r"\b[\w-]+\.(?:in|co|com|app|io)/\S*", _I)

# ---------------------------------------------------------------- who is posting
_NO_BROKER_RE = re.compile(
    r"\b(no|zero|without|nil|0|free of|no need of|don'?t want)\s*-?\s*(brokerage|brokers?|commission|middlem[ae]n)"
    r"|brokers?\s*(please\s*)?(excuse|stay away|don'?t|do not|not allowed|keep away)"
    r"|(owner|direct)\s+(listing|post|here)|direct(ly)? from (the )?owner|no middlem[ae]n",
    _I,
)
_BROKER_RE = re.compile(
    r"\b(brokerage|broker|commission|service charges?|realty|realtors?|real estate|properties\b|estates\b|"
    r"agent|consultant|multiple (options|flats|properties)|many (more )?options|more options available|"
    r"dm for (more )?options|we have (flats|houses|options))",
    _I,
)
_OWNER_RE = re.compile(
    r"\b(i am the owner|i'm the owner|owner here|from owner|by owner|direct owner|landlord|"
    r"my (own )?(flat|house|apartment|property)|our (own )?(flat|house|apartment|property)|owner posting)\b",
    _I,
)
_TENANT_RE = re.compile(
    r"\b(moving out|vacating|relocating|shifting out|leaving (bangalore|bengaluru|the city)|handover|hand over|"
    r"take over|takeover|replacement|outgoing tenant|current tenant|my lease|i am leaving|we are leaving|"
    r"transfer(ring)? (the )?(flat|lease))\b",
    _I,
)

# ---------------------------------------------------------------- fields
_BHK_RE = re.compile(r"\b([1-5])\s*-?\s*(?:\.5\s*)?b\.?\s?h\.?\s?k\b", _I)
_BHK_WORD_RE = re.compile(r"\b(one|two|three|single|double)\s*-?\s*bhk\b", _I)
_BHK_WORDS = {"one": 1, "single": 1, "two": 2, "double": 2, "three": 3}

_AMOUNT = r"(?:rs\.?|inr|₹)?\s*(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*(k|thousand|l|lakhs?|lacs?)?\b"
_RENT_RE = re.compile(r"\b(rent(al)?|rent amount|monthly)\b\s*(is|of|:|-|–|=|@|at)?\s*" + _AMOUNT, _I)
_RENT_LOOSE_RE = re.compile(r"(?:rs\.?|inr|₹)\s*(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*(k|l|lakhs?)?\b|\b(\d{2}(?:\.\d)?)\s*k\b", _I)
_DEPOSIT_RE = re.compile(
    r"\b(deposit|advance|security)\b\s*(amount)?\s*(is|of|:|-|–|=|@)?\s*"
    r"((\d+(?:\.\d+)?)\s*(months?|mo)\b|" + _AMOUNT + r")",
    _I,
)
_FURNISH_RE = re.compile(r"\b(fully[- ]?furnished|semi[- ]?furnished|un-?furnished|non[- ]?furnished|furnished)\b", _I)
_MOVEIN_RE = re.compile(
    r"\b(available (from|by|on|immediately|now)|availability|move[- ]?in|vacant from|ready to move|"
    r"from (\d{1,2}(st|nd|rd|th)?\s*)?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*|immediate(ly)?)"
    r"[^.\n]{0,35}",
    _I,
)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?([6-9]\d{2}[\s-]?\d{2}[\s-]?\d{2}[\s-]?\d{3}|[6-9]\d{4}[\s-]?\d{5})(?!\d)")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def _to_rupees(num: str, unit: str | None) -> int | None:
    try:
        v = float(num.replace(",", ""))
    except ValueError:
        return None
    u = (unit or "").lower()
    if u in ("k", "thousand"):
        v *= 1000
    elif u.startswith(("l", "lac", "lakh")):
        v *= 100000
    return int(v)


def _rent(text: str) -> int | None:
    for m in _RENT_RE.finditer(text):
        v = _to_rupees(m.group(4), m.group(5))
        if v and 3000 <= v <= 300000:
            return v
    # Fall back to a bare money figure in a plausible monthly-rent range.
    for m in _RENT_LOOSE_RE.finditer(text):
        if m.group(3):
            v = _to_rupees(m.group(3), "k")
        else:
            v = _to_rupees(m.group(1), m.group(2))
        if v and 5000 <= v <= 150000:
            return v
    return None


def _deposit(text: str) -> str:
    m = _DEPOSIT_RE.search(text)
    if not m:
        return ""
    if m.group(5):
        return f"{m.group(5)} months"
    v = _to_rupees(m.group(7), m.group(8))
    return str(v) if v else ""


def _bhk(text: str) -> int | None:
    m = _BHK_RE.search(text)
    if m:
        return int(m.group(1))
    m = _BHK_WORD_RE.search(text)
    if m:
        return _BHK_WORDS[m.group(1).lower()]
    return None


def _furnishing(text: str) -> str:
    m = _FURNISH_RE.search(text)
    if not m:
        return ""
    w = m.group(1).lower().replace(" ", "-")
    if w.startswith("fully"):
        return "fully furnished"
    if w.startswith("semi"):
        return "semi furnished"
    if w.startswith(("un", "non")):
        return "unfurnished"
    return "furnished"


def _phones(text: str) -> list[str]:
    out: list[str] = []
    for m in _PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(1))
        if len(digits) == 10 and digits not in out:
            out.append(digits)
    return out


_BROKER_NAME_RE = re.compile(r"realt|propert|estate|broker|housing|homes|rentals|infra|developers", _I)


def classify_poster(text: str, author: str = "") -> str:
    # Account names like @NBRREALTORS or "XYZ Properties" mark a business.
    if author and _BROKER_NAME_RE.search(author):
        return "broker"
    blob = f"{text}\n{author}"
    no_broker = bool(_NO_BROKER_RE.search(blob))
    # Remove the "no brokers" phrases before looking for broker words.
    stripped = _NO_BROKER_RE.sub(" ", blob)
    broker = bool(_BROKER_RE.search(stripped))
    if broker:
        return "broker"
    if _TENANT_RE.search(text):
        return "outgoing_tenant"
    if _OWNER_RE.search(text) or no_broker:
        return "owner"
    return "unclear"


def classify_kind(text: str) -> str:
    # Hashtags like #flatsandflatmates say nothing about this post.
    text = re.sub(r"#\w+", " ", text)
    if _ROOM_RE.search(text):
        return "room"
    if _SEEKER_RE.search(text) and not _OFFER_RE.search(text):
        return "seeker"
    if not _OFFER_RE.search(text):
        return "other"  # talk about rents, ads, news: no flat on offer
    return "listing"


def interpret(post: RawPost, office_lat: float, office_lon: float) -> Lead:
    t = post.text
    s = post.structured
    lead = Lead(
        source=post.source, url=post.url, text=t, author=post.author,
        posted_at=post.posted_at, where=post.where,
    )
    flags = lead.flags

    lead.bhk = s.get("bhk") or _bhk(t)
    lead.rent = s.get("rent") or _rent(t)
    lead.deal = s.get("deal") or (
        "lease" if not lead.rent and re.search(r"\b(for lease|lease amount|bhogya)\b", t, _I) else "rent")
    if lead.deal == "lease":
        flags.append("LEASE: one lump sum (shown as deposit), no monthly rent")
    if lead.rent is not None and lead.rent < 2000:
        flags.append(f"listed rent ₹{lead.rent} looks like a placeholder: ask the owner")
        lead.rent = None
    elif lead.rent is not None and lead.rent > 200000:
        flags.append(f"listed rent ₹{lead.rent:,} looks wrong (typo, lease or sale price): ask the owner")
        lead.rent = None
    lead.deposit = str(s["deposit"]) if s.get("deposit") else _deposit(t)
    lead.furnishing = s.get("furnishing") or _furnishing(t)
    if s.get("available_from"):
        lead.available_from = s["available_from"]
    else:
        m = _MOVEIN_RE.search(t)
        lead.available_from = m.group(0).strip() if m else ""
    lead.address = s.get("address", "")
    lead.phones = _phones(t)
    lead.emails = sorted(set(_EMAIL_RE.findall(t)))

    if s.get("lat") is not None and s.get("lon") is not None:
        lead.lat, lead.lon = s["lat"], s["lon"]
        lead.locality = s.get("locality", "")
        lead.distance_basis = "locality" if s.get("approx_location") else "exact"
        if s.get("approx_location"):
            flags.append("map pin is the area centre, not the flat")
    else:
        locs = geo.find_localities(f"{s.get('locality', '')} {t}")
        if locs:
            lead.locality, lead.lat, lead.lon = locs[0]
            lead.distance_basis = "locality"
            if len(locs) > 1:
                flags.append("several areas named: " + ", ".join(n for n, _, _ in locs))
    if lead.lat is not None:
        lead.distance_km = round(geo.haversine_km(office_lat, office_lon, lead.lat, lead.lon), 2)

    if s.get("poster_type"):
        lead.poster_type = s["poster_type"]
    else:
        lead.poster_type = classify_poster(t, post.author)
    lead.kind = s.get("kind") or classify_kind(t)
    if lead.kind == "other" and lead.bhk and (lead.rent or lead.deposit):
        # No "available / for rent" wording, but names a flat with a price: keep it, as unclear.
        lead.kind = "listing"
        if lead.poster_type != "broker":
            lead.poster_type = "unclear"
        flags.append("no explicit offer wording: may be discussion, not a listing")
    if post.relay and lead.poster_type in ("owner", "outgoing_tenant", "unclear"):
        lead.poster_type = "unclear"
        flags.append("relayed by a channel admin: 'owner / no brokerage' is their claim, not verified")
    if not s and lead.poster_type != "broker" and _SITE_RE.search(t):
        lead.poster_type = "unclear"
        flags.append("links to a listing website: owner / no-brokerage claim not verified")

    if s:
        flags.append("fields from the site's own data")
        flags.extend(s.get("unverified", []))
    else:
        flags.append("fields parsed from free text, not checked")
        for name, val in (("BHK", lead.bhk), ("rent", lead.rent), ("deposit", lead.deposit),
                          ("furnishing", lead.furnishing), ("move-in date", lead.available_from),
                          ("location", lead.locality)):
            if not val:
                flags.append(f"{name} not stated")
        if not lead.phones and not lead.emails:
            flags.append("no contact in post")
    if not post.posted_at:
        flags.append("post date unknown")
    return lead
