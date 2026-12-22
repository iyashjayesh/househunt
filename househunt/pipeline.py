"""Collect from every source, interpret, de-duplicate, filter and rank."""

from __future__ import annotations

import datetime as dt
import json
import re
import time
from dataclasses import asdict
from pathlib import Path

from . import parse
from .log import FAILURES, log
from .models import Lead, RawPost

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

# Share of the time budget per source, in the order they run.
_SHARES = {"nobroker": 0.08, "magicbricks": 0.07, "flatdhundo": 0.06, "flatx": 0.10, "findmyroom": 0.03,
           "housingbangalore": 0.03, "ghosla": 0.03, "flatsdaily": 0.10, "zrent": 0.06, "flashmates": 0.01,
           "ghar4rent": 0.01, "werentt": 0.01, "makemystay": 0.03, "easyhousehunt": 0.01, "reddit": 0.05, "facebook": 0.48, "x": 0.20}  # in call order


def collect(cfg: dict, minutes: float, only: set[str] | None, headless: bool) -> list[RawPost]:
    start = time.time()
    end = start + minutes * 60
    age = cfg["search"]["max_age_days"]

    def want(s: str) -> bool:
        return (only is None or s in only) and cfg.get(s, {}).get("enabled", True)

    active = [s for s in _SHARES if want(s)]

    def deadline_for(s: str) -> float:
        # Each source gets its share of whatever time is left, so unused time rolls forward.
        left = end - time.time()
        rest = sum(_SHARES[a] for a in active[active.index(s):])
        return time.time() + left * _SHARES[s] / rest

    posts: list[RawPost] = []
    if want("nobroker"):
        from .sources import nobroker
        s = cfg["search"]
        rr = (s["min_rent"], s["max_rent"]) if "max_rent" in s else None
        posts += nobroker.fetch(cfg["areas"], cfg["nobroker"].get("max_pages_per_area", 4), age,
                                deadline_for("nobroker"), rent_range=rr)
    if want("magicbricks"):
        from .sources import magicbricks
        c = cfg["magicbricks"]
        posts += magicbricks.fetch(c["area_slugs"], c.get("max_pages_per_area", 4), age, deadline_for("magicbricks"))
    if want("flatdhundo"):
        from .sources import flatdhundo
        c = cfg["flatdhundo"]
        posts += flatdhundo.fetch(c["areas"], c.get("max_pages_per_area", 8), age, deadline_for("flatdhundo"))
    if want("flatx"):
        from .sources import flatx
        posts += flatx.fetch(cfg["flatx"]["locality_regex"], age, deadline_for("flatx"))
    if want("findmyroom"):
        from .sources import findmyroom
        posts += findmyroom.fetch(cfg["findmyroom"]["areas"], age, deadline_for("findmyroom"))
    if want("housingbangalore"):
        from .sources import housingbangalore
        posts += housingbangalore.fetch(age, deadline_for("housingbangalore"))
    loc_re = cfg.get("flatx", {}).get("locality_regex", "hsr[a-z0-9-]*|btm[a-z0-9-]*")
    if want("ghosla"):
        from .sources import ghosla
        c = cfg["ghosla"]
        posts += ghosla.fetch(c["areas"], c["pages"], deadline_for("ghosla"))
    if want("flatsdaily"):
        from .sources import flatsdaily
        posts += flatsdaily.fetch(loc_re, age, deadline_for("flatsdaily"), cfg.get("flatsdaily", {}).get("max_listings", 250))
    if want("zrent"):
        from .sources import zrent
        posts += zrent.fetch(age, deadline_for("zrent"), cfg.get("zrent", {}).get("max_listings", 200))
    if want("flashmates"):
        from .sources import small_sites
        posts += small_sites.fetch_flashmates(deadline_for("flashmates"))
    if want("ghar4rent"):
        from .sources import small_sites
        posts += small_sites.fetch_ghar4rent(cfg["ghar4rent"]["areas"], deadline_for("ghar4rent"))
    if want("werentt"):
        from .sources import small_sites
        posts += small_sites.fetch_werentt(loc_re, deadline_for("werentt"))
    if want("makemystay"):
        from .sources import small_sites
        posts += small_sites.fetch_makemystay(cfg["makemystay"]["areas"], deadline_for("makemystay"))
    if want("easyhousehunt"):
        from .sources import small_sites
        posts += small_sites.fetch_easyhousehunt(deadline_for("easyhousehunt"))
    if want("reddit"):
        from .sources import reddit
        c = cfg["reddit"]
        posts += reddit.fetch(c["subreddits"], c["queries"], age, deadline_for("reddit"))
    if want("facebook") or want("x"):
        from .browser import open_browser
        try:
            with open_browser(headless=headless) as ctx:
                if want("facebook"):
                    from .sources import facebook
                    posts += facebook.fetch(ctx, cfg["facebook"], age, deadline_for("facebook"))
                if want("x"):
                    from .sources import x
                    c = cfg["x"]
                    posts += x.fetch(ctx, c["queries"], age, c.get("scrolls_per_query", 4), deadline_for("x"))
        except Exception as e:  # browser failed to start, profile locked, etc.
            log("browser", f"FAILED to run the browser sources: {e}", error=True)
    log("collect", f"{len(posts)} raw posts in {int(time.time() - start)}s from: {', '.join(active)}")
    return posts


def _fingerprint(text: str) -> str:
    t = re.sub(r"#\w+|https?://\S+", " ", text.lower())
    t = re.sub(r"[^a-z0-9]", "", t)
    return t[:200] if len(t) >= 60 else ""


def dedupe(leads: list[Lead]) -> list[Lead]:
    """Merge posts sharing a URL, a phone number, or the same text (cross-posts)."""
    parent = list(range(len(leads)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first: dict[str, int] = {}
    for i, l in enumerate(leads):
        keys = [f"url:{l.url}"] + [f"tel:{p}" for p in l.phones]
        fp = _fingerprint(l.text)
        if fp and l.source not in ("nobroker", "magicbricks"):  # their titles are templated, not unique
            keys.append(f"fp:{fp}")
        if l.distance_basis == "exact" and l.rent and l.bhk:
            # Same flat listed on NoBroker and MagicBricks: same pin, rent and size.
            keys.append(f"geo:{l.lat:.4f},{l.lon:.4f}:{l.rent}:{l.bhk}")
        for k in keys:
            if k in first:
                parent[find(i)] = find(first[k])
            else:
                first[k] = i

    groups: dict[int, list[Lead]] = {}
    for i, l in enumerate(leads):
        groups.setdefault(find(i), []).append(l)

    def richness(l: Lead) -> int:
        return sum(bool(v) for v in (l.bhk, l.rent, l.deposit, l.furnishing, l.available_from, l.locality, l.phones))

    out = []
    for g in groups.values():
        g.sort(key=richness, reverse=True)
        best = g[0]
        for other in g[1:]:
            if other.url != best.url and other.url not in best.also_seen_at:
                best.also_seen_at.append(other.url)
            for p in other.phones:
                if p not in best.phones:
                    best.phones.append(p)
        if len(g) > 1:
            best.flags.append(f"merged {len(g)} copies (same link, phone or text)")
            # A phone number shared by different listings is a broker signal.
            if len({_fingerprint(l.text) for l in g}) > 2 and best.poster_type != "broker":
                best.flags.append("same phone on several different posts: possible broker")
        out.append(best)
    return out


def _age_days(posted_at: str) -> float | None:
    if not posted_at[:4].isdigit():
        return None
    try:
        d = dt.datetime.fromisoformat(posted_at)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=IST)
    return (dt.datetime.now(IST) - d).total_seconds() / 86400


def triage(leads: list[Lead], cfg: dict) -> dict[str, list[Lead]]:
    s = cfg["search"]
    max_km, max_age = s["max_distance_km"], s["max_age_days"]
    buckets: dict[str, list[Lead]] = {"leads": [], "unclear_broker": [], "excluded": []}
    for l in leads:
        why = ""
        age = _age_days(l.posted_at)
        if l.kind == "room":
            why = "single room / flatmate"
        elif l.kind == "seeker":
            why = "someone looking for a flat, not offering one"
        elif l.kind == "other":
            why = "no flat on offer (discussion, ad or news)"
        elif l.bhk is not None and l.bhk not in (1, 2):
            why = f"{l.bhk} BHK"
        elif l.poster_type == "broker":
            why = "broker or brokerage mentioned"
        elif l.deal == "lease" and s.get("exclude_leases", True):
            why = "lease (one lump sum), not monthly rent"
        elif l.rent is not None and l.rent > s.get("max_rent", 10**9):
            why = f"rent ₹{l.rent:,} is over the ₹{s['max_rent']:,} budget"
        elif l.rent is not None and l.rent < s.get("min_rent", 0):
            why = f"rent ₹{l.rent:,} is under the ₹{s['min_rent']:,} budget floor"
        elif l.distance_km is None and l.source in s.get("citywide_sources", []):
            why = "area not recognised (city-wide channel, likely outside the search area)"
        elif l.distance_km is not None and l.distance_km > max_km:
            why = f"{l.distance_km} km away (limit {max_km})"
        elif age is not None and age > max_age:
            why = f"posted {int(age)} days ago"
        if why:
            l.flags.insert(0, "excluded: " + why)
            buckets["excluded"].append(l)
            continue
        if l.rent is None:
            l.flags.append("rent unknown: check it is within budget")
        if l.bhk is None:
            l.flags.append("BHK unknown: check it is a whole flat")
        if l.distance_km is None:
            l.flags.append("location unknown: not ranked by distance")
        unclear = l.poster_type == "unclear" or any("possible broker" in f for f in l.flags)
        (buckets["unclear_broker"] if unclear else buckets["leads"]).append(l)

    def key(l: Lead):
        age = _age_days(l.posted_at)
        return (l.distance_km is None, l.distance_km or 0, age if age is not None else 999)

    for b in ("leads", "unclear_broker"):
        buckets[b].sort(key=key)
    return buckets


_SURROGATE = re.compile(r"[\ud800-\udfff]")


def _clean(v):
    """Drop lone UTF-16 surrogates (half an emoji, from text a site cut short): they can't be written as UTF-8."""
    if isinstance(v, str):
        return _SURROGATE.sub("", v)
    if isinstance(v, list):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    return v


def _scrub(p: RawPost) -> RawPost:
    return RawPost(**{k: _clean(v) for k, v in asdict(p).items()})


def _merge_store(fresh: list[RawPost], store: Path | None) -> list[RawPost]:
    """Keep every post ever collected (newest copy wins), so repeated runs add up."""
    if store is None:
        return fresh
    by_url: dict[str, RawPost] = {}
    if store.exists():
        try:
            saved = json.loads(store.read_text(encoding="utf-8"))
        except ValueError as e:
            bad = store.with_suffix(".corrupt.json")
            store.replace(bad)
            log("store", f"FAILED reading {store.name} ({e}); moved it to {bad.name}, starting a new store", error=True)
            saved = []
        for d in saved:
            by_url[d["url"]] = RawPost(**d)
    before = len(by_url)
    for p in fresh:
        by_url[p.url] = p
    store.parent.mkdir(exist_ok=True)
    # Write to a temp file and swap it in, so a crash mid-write never empties the store.
    tmp = store.with_suffix(".tmp")
    tmp.write_text(json.dumps([asdict(p) for p in by_url.values()], ensure_ascii=False), encoding="utf-8")
    tmp.replace(store)
    log("store", f"{len(by_url) - before} new posts this run; {len(by_url)} kept across all runs")
    return list(by_url.values())


def run(cfg: dict, minutes: float, only: set[str] | None, headless: bool,
        store: Path | None = None) -> tuple[dict[str, list[Lead]], list[str], int]:
    raw = _merge_store([_scrub(p) for p in collect(cfg, minutes, only, headless)], store)
    o = cfg["office"]
    leads = [parse.interpret(p, o["lat"], o["lon"]) for p in raw]
    leads = dedupe(leads)
    return triage(leads, cfg), list(FAILURES), len(raw)
