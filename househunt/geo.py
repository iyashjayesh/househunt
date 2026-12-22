"""Locality lookup and distance to the office.

Coordinates are approximate locality centroids. HSR sector points were derived
from NoBroker listings that name the sector (Dec 2026); the rest are rough
centroids. A lead whose distance comes from a centroid is marked
distance_basis="locality" so it is never mistaken for an exact location.
"""

from __future__ import annotations

import math
import re

# alias -> (canonical name, lat, lon). Longer / more specific aliases win.
_LOCALITIES: dict[str, tuple[str, float, float]] = {}


def _add(name: str, lat: float, lon: float, *aliases: str) -> None:
    for a in (name, *aliases):
        _LOCALITIES[a.lower()] = (name, lat, lon)


_add("HSR Layout Sector 6", 12.9149, 77.6355, "hsr sector 6", "sector 6 hsr", "6th sector hsr", "hsr 6th sector", "sector-6 hsr", "hsr layout 6th sector")
_add("HSR Layout Sector 7", 12.9100, 77.6345, "hsr sector 7", "sector 7 hsr", "7th sector hsr", "hsr 7th sector", "hsr layout 7th sector")
_add("HSR Layout Sector 3", 12.9090, 77.6420, "hsr sector 3", "sector 3 hsr", "3rd sector hsr", "hsr 3rd sector", "hsr layout 3rd sector")
_add("HSR Layout Sector 4", 12.9155, 77.6418, "hsr sector 4", "sector 4 hsr", "4th sector hsr", "hsr 4th sector", "hsr layout 4th sector")
_add("HSR Layout Sector 5", 12.9168, 77.6381, "hsr sector 5", "sector 5 hsr", "5th sector hsr", "hsr 5th sector", "hsr layout 5th sector")
_add("HSR Layout Sector 1", 12.9121, 77.6446, "hsr sector 1", "sector 1 hsr", "1st sector hsr", "hsr 1st sector", "hsr layout 1st sector")
_add("HSR Layout", 12.9116, 77.6389, "hsr", "hsr layout", "h.s.r", "hsrlayout")
_add("Bommanahalli", 12.9030, 77.6240, "bommanahalli", "bommanhalli", "bomanahalli")
_add("Teachers Colony", 12.9290, 77.6280, "teachers colony", "teacher's colony", "teachers' colony")
_add("BTM Layout", 12.9166, 77.6101, "btm", "btm layout", "btm 2nd stage", "btm 1st stage", "btm layout 2nd stage", "btm layout 1st stage")
_add("Madiwala", 12.9226, 77.6174, "madiwala", "madivala")
_add("Silk Board", 12.9177, 77.6233, "silk board", "silkboard")
_add("Agara", 12.9230, 77.6500, "agara")
_add("Jakkasandra", 12.9260, 77.6330, "jakkasandra")
_add("Parangipalya", 12.9110, 77.6450, "parangipalya", "parangi palya")
_add("Mangammanapalya", 12.9040, 77.6330, "mangammanapalya", "mangammana palya")
_add("Garvebhavipalya", 12.8990, 77.6300, "garvebhavipalya", "garvebhavi palya")
_add("Hosapalaya", 12.9067, 77.6381, "hosapalaya", "hosapalya", "muneshwara nagar")
_add("Hongasandra", 12.8960, 77.6260, "hongasandra")
_add("Kudlu Gate", 12.8930, 77.6400, "kudlu gate", "kudlugate")
_add("Kudlu", 12.8890, 77.6500, "kudlu")
_add("Somasundarapalya", 12.9050, 77.6530, "somasundarapalya", "somasundara palya")
_add("Haralur", 12.9070, 77.6620, "haralur", "haralur road")
_add("Singasandra", 12.8850, 77.6440, "singasandra")
_add("Koramangala", 12.9352, 77.6245, "koramangala", "kormangala")
_add("Ejipura", 12.9400, 77.6280, "ejipura")
_add("Ibblur", 12.9230, 77.6640, "ibblur")
_add("Bellandur", 12.9260, 77.6760, "bellandur")
_add("Sarjapur Road", 12.9100, 77.6850, "sarjapur road", "sarjapura road")
_add("Begur", 12.8760, 77.6280, "begur")
_add("Arekere", 12.8870, 77.6000, "arekere")
_add("Hulimavu", 12.8780, 77.6050, "hulimavu")
_add("JP Nagar", 12.9080, 77.5850, "jp nagar", "j p nagar", "j.p. nagar")
_add("Jayanagar", 12.9250, 77.5840, "jayanagar")
_add("Electronic City", 12.8450, 77.6600, "electronic city", "e-city", "ecity")

_ALIASES = sorted(_LOCALITIES, key=len, reverse=True)
_ALIAS_RE = re.compile(r"(?<![a-z])(" + "|".join(re.escape(a) for a in _ALIASES) + r")(?![a-z])")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def find_localities(text: str) -> list[tuple[str, float, float]]:
    """Every distinct known locality mentioned, most specific match first."""
    t = text.lower()
    found: list[tuple[str, float, float]] = []
    seen: set[str] = set()
    for m in _ALIAS_RE.finditer(t):
        name, lat, lon = _LOCALITIES[m.group(1)]
        if name not in seen:
            seen.add(name)
            found.append((name, lat, lon))
    # "Sector 3" without "HSR" in a post that names HSR: read it as the HSR sector.
    if any(n == "HSR Layout" for n, _, _ in found) and not any(n.startswith("HSR Layout Sector") for n, _, _ in found):
        m = re.search(r"\bsector[\s-]*(\d)\b|\b(\d)(?:st|nd|rd|th)\s+sector\b", t)
        if m:
            key = f"hsr sector {m.group(1) or m.group(2)}"
            if key in _LOCALITIES:
                found.insert(0, _LOCALITIES[key])
    # A sector match makes the plain "HSR Layout" match redundant.
    if any(n.startswith("HSR Layout Sector") for n, _, _ in found):
        found = [f for f in found if f[0] != "HSR Layout"]
    return found
