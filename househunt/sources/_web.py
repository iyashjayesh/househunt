"""Small helpers shared by the plain-HTTP sources: client, sitemaps, JSON-LD, dates."""

from __future__ import annotations

import datetime as dt
import html as _html
import json
import re
import time

import httpx

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_LD = re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S)
_URL = re.compile(r"<url>\s*<loc>([^<]+)</loc>\s*(?:<lastmod>([^<]+)</lastmod>)?")
_NEXT = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": UA}, timeout=40, follow_redirects=True)


def ld_blocks(page: str) -> list[dict]:
    """Every schema.org object in the page's JSON-LD, with lists and @graph flattened."""
    out: list[dict] = []
    for raw in _LD.findall(page):
        try:
            j = json.loads(raw)
        except ValueError:
            continue
        for x in j if isinstance(j, list) else [j]:
            if isinstance(x, dict):
                out += [g for g in x["@graph"] if isinstance(g, dict)] if "@graph" in x else [x]
    return out


def ld_first(blocks: list[dict], *types: str) -> dict | None:
    for b in blocks:
        t = b.get("@type")
        if (t in types) if isinstance(t, str) else any(x in types for x in (t or [])):
            return b
    return None


def next_data(page: str) -> dict | None:
    m = _NEXT.search(page)
    try:
        return json.loads(m.group(1))["props"]["pageProps"] if m else None
    except (ValueError, KeyError):
        return None


def sitemap(c: httpx.Client, url: str) -> list[tuple[str, str]]:
    """(loc, lastmod) for every URL in a sitemap, following one level of sitemap index."""
    r = c.get(url)
    r.raise_for_status()
    if "<sitemapindex" not in r.text:
        return _URL.findall(r.text)
    out: list[tuple[str, str]] = []
    for sub in re.findall(r"<loc>([^<]+)</loc>", r.text):
        s = c.get(sub.strip())
        s.raise_for_status()
        out += _URL.findall(s.text)
        time.sleep(0.5)
    return out


def text(page: str) -> str:
    page = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page, flags=re.S)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def to_int(x) -> int | None:
    try:
        return int(float(str(x).replace(",", ""))) or None
    except (TypeError, ValueError):
        return None


def iso_ist(utc: str | None) -> str:
    """'2026-12-18T12:40:17.000Z' -> IST ISO minutes; '' when unparseable."""
    s = (utc or "").strip().replace("Z", "+00:00")
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        return ""
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(IST).isoformat(timespec="minutes")


def older_than(iso: str, days: int) -> bool:
    if not iso:
        return False
    try:
        return dt.datetime.fromisoformat(iso) < dt.datetime.now(IST) - dt.timedelta(days=days)
    except ValueError:
        return False
