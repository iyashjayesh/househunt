"""Facebook groups, read with your own logged-in session. Read-only.

Checked against facebook.com on 2026-12-21:
- joined groups are links on /groups/joins/
- each post in a group feed is a child of [role=feed] holding
  [data-ad-rendering-role=story_message] (the post text)
- the timestamp link has a placeholder href ("?__cft__...") until a real mouse
  hover; after it, the href is /groups/<id>/posts/<post id>/ and a
  [role=tooltip] shows the full date ("Sunday 20 December 2026 at 22:24")

It never clicks Join, Like, Comment or Message. The only clicks are on the
"See more" toggle inside a post's own text.
"""

from __future__ import annotations

import datetime as dt
import re
import time

from playwright.sync_api import BrowserContext, Page
from playwright.sync_api import Error as PWError

from ..log import log
from ..models import RawPost

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

_JS_JOINED = """
() => {
  const out = {};
  for (const a of document.querySelectorAll('a[href*="/groups/"]')) {
    const href = a.href.split('?')[0];
    const m = href.match(/facebook\\.com\\/groups\\/([^/]+)\\/?$/);
    if (!m || ['joins','feed','discover','create'].includes(m[1])) continue;
    const name = (a.innerText || '').split('\\n')[0].trim();
    if (name && !out[m[1]]) out[m[1]] = name;
  }
  return out;
}
"""

# Marks posts not yet processed and returns their ids.
_JS_MARK = """
() => {
  const ids = [];
  const posts = [...document.querySelectorAll('[role="feed"] > div')]
      .filter(k => k.querySelector('[data-ad-rendering-role="story_message"]') && !k.dataset.hhDone);
  for (const k of posts) {
    const id = 'p' + Math.random().toString(36).slice(2, 9);
    k.dataset.hhDone = id;
    ids.push(id);
  }
  return ids;
}
"""

_JS_READ = """
(id) => {
  const k = document.querySelector(`[data-hh-done="${id}"]`);
  if (!k) return null;
  const msg = k.querySelector('[data-ad-rendering-role="story_message"]');
  const h = k.querySelector('h2, h3, h4');
  const links = [...k.querySelectorAll('a')].map(a => a.href)
      .filter(h => /\\/groups\\/[^/]+\\/(posts|permalink)\\/\\d+/.test(h));
  return {
    text: msg ? msg.innerText : '',
    author: h ? h.innerText.split('\\n')[0].trim() : '',
    permalink: links.length ? links[0].split('?')[0] : '',
  };
}
"""

# Tag the first visible link with a placeholder href: the timestamp under the author name.
_JS_TAG_TS = """
(id) => {
  const k = document.querySelector(`[data-hh-done="${id}"]`);
  if (!k) return false;
  const cands = [...k.querySelectorAll('a')].filter(a => {
    const h = a.getAttribute('href') || '';
    const r = a.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && (h.startsWith('?') || /\\/posts\\/|permalink/.test(h));
  });
  if (!cands.length) return false;
  cands[0].setAttribute('data-hh-ts', id);
  return true;
}
"""

_DATE_RE = re.compile(r"(\d{1,2}) (\w+) (\d{4}) at (\d{1,2}):(\d{2})")


_DATE_US_RE = re.compile(r"(\w+) (\d{1,2}), (\d{4}) at (\d{1,2}):(\d{2})\s*([AP]M)", re.IGNORECASE)


def _parse_tooltip(s: str) -> str:
    """'Monday 21 December 2026 at 01:04' or 'Monday, December 21, 2026 at 1:04 AM' -> ISO."""
    m = _DATE_RE.search(s or "")
    if not m:
        u = _DATE_US_RE.search(s or "")
        if u:
            try:
                d = dt.datetime.strptime(f"{u.group(1)} {u.group(2)} {u.group(3)} {u.group(4)}:{u.group(5)} {u.group(6).upper()}",
                                         "%B %d %Y %I:%M %p")
                return d.replace(tzinfo=IST).isoformat(timespec="minutes")
            except ValueError:
                pass
        return s.strip() if s else ""
    try:
        d = dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)}:{m.group(5)}", "%d %B %Y %H:%M")
        return d.replace(tzinfo=IST).isoformat(timespec="minutes")
    except ValueError:
        return s.strip()


def joined_groups(page: Page) -> dict[str, str]:
    page.goto("https://www.facebook.com/groups/joins/", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    if page.locator('input[name="email"]').count():
        raise RuntimeError("not logged in to Facebook: run `uv run househunt login` first")
    seen: dict[str, str] = {}
    for _ in range(6):  # the list lazy-loads
        seen.update(page.evaluate(_JS_JOINED))
        page.mouse.wheel(0, 4000)
        page.wait_for_timeout(1200)
    return seen


def _read_post(page: Page, pid: str) -> dict | None:
    k = page.locator(f'[data-hh-done="{pid}"]')
    try:
        k.scroll_into_view_if_needed(timeout=5000)
        # Expand truncated text: "See more" lives inside the message element.
        more = k.locator('[data-ad-rendering-role="story_message"] [role="button"]', has_text=re.compile(r"^See more$"))
        if more.count():
            more.first.click(timeout=3000)
            page.wait_for_timeout(400)
        posted = ""
        if page.evaluate(_JS_TAG_TS, pid):
            ts = page.locator(f'[data-hh-ts="{pid}"]')
            ts.hover(timeout=4000)
            page.wait_for_timeout(700)
            tip = page.locator('[role="tooltip"]')
            if tip.count():
                posted = _parse_tooltip(tip.last.inner_text(timeout=2000))
        data = page.evaluate(_JS_READ, pid)
        page.mouse.move(5, 5)  # drop the hover so the next tooltip is fresh
    except PWError as e:
        log("facebook", f"could not read one post: {str(e).splitlines()[0]}", error=True)
        return None
    if data is not None:
        data["posted_at"] = posted
    return data


def scrape_group(page: Page, gid: str, name: str, max_posts: int, max_age_days: int, deadline: float) -> list[RawPost]:
    url = f"https://www.facebook.com/groups/{gid}/?sorting_setting=CHRONOLOGICAL"
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(3500)
    if not page.locator('[role="feed"]').count():
        log("facebook", f"FAILED: no post feed on group '{name}' ({gid}); not a member, or the page layout changed", error=True)
        return []
    cutoff = dt.datetime.now(IST) - dt.timedelta(days=max_age_days)
    out: list[RawPost] = []
    stale_rounds, too_old = 0, 0
    while len(out) < max_posts and time.time() < deadline:
        ids = page.evaluate(_JS_MARK)
        if not ids:
            stale_rounds += 1
            if stale_rounds >= 4:
                break
        else:
            stale_rounds = 0
        for pid in ids:
            d = _read_post(page, pid)
            if not d or not d["text"].strip():
                continue
            if not d["permalink"]:
                log("facebook", f"post by '{d['author']}' in '{name}': no permalink found, using group link", error=True)
            out.append(RawPost(
                source="facebook",
                url=d["permalink"] or url,
                text=d["text"],
                author=d["author"],
                posted_at=d["posted_at"],
                where=f"FB group: {name}",
            ))
            if d["posted_at"][:4].isdigit() and dt.datetime.fromisoformat(d["posted_at"]) < cutoff:
                too_old += 1
        if too_old >= 3:  # chronological feed: we're past the date window
            break
        page.mouse.wheel(0, 2500)
        page.wait_for_timeout(1800)
    log("facebook", f"group '{name}': {len(out)} posts read")
    return out


def fetch(ctx: BrowserContext, cfg: dict, max_age_days: int, deadline: float) -> list[RawPost]:
    page = ctx.new_page()
    try:
        groups = joined_groups(page)
    except (RuntimeError, PWError) as e:
        log("facebook", f"FAILED: {e}", error=True)
        page.close()
        return []
    kw = re.compile("|".join(cfg.get("group_name_keywords", [])), re.IGNORECASE)
    chosen = {gid: n for gid, n in groups.items() if kw.search(n)}
    for extra in cfg.get("extra_group_ids", []):
        chosen.setdefault(str(extra), str(extra))
    log("facebook", f"{len(groups)} joined groups, {len(chosen)} match rental keywords")
    skipped = sorted(set(groups) - set(chosen))
    if skipped:
        log("facebook", "not scanned (names don't match keywords): " + "; ".join(groups[g] for g in skipped))

    posts: list[RawPost] = []
    per_group_budget = max(60.0, (deadline - time.time()) / max(1, len(chosen)))
    for gid, name in chosen.items():
        if time.time() > deadline:
            log("facebook", "time budget used up, stopping", error=True)
            break
        try:
            posts += scrape_group(page, gid, name, cfg.get("max_posts_per_group", 60), max_age_days,
                                  min(deadline, time.time() + per_group_budget))
        except PWError as e:
            log("facebook", f"FAILED group '{name}': {str(e).splitlines()[0]}", error=True)
        page.wait_for_timeout(2000)
    page.close()
    return posts
