# househunt

Find **whole 1BHK / 2BHK rental flats posted by owners or outgoing tenants** near a point
in Bengaluru, without wading through broker spam.

It pulls listings from several sites, drops brokers, rooms, flatmate posts and anything
outside your budget, merges duplicates, ranks what's left by distance, and writes one
sortable, filterable HTML table.

It only **reads public pages**. It never logs in for you, messages anyone, posts, joins
groups, or gets around a login wall or bot block.

## Quick start

```bash
git clone <this repo> && cd house-hunt
uv sync                                   # needs Python 3.13 and uv
cp config.toml config.local.toml          # then edit your location and budget
uv run househunt run --only nobroker,magicbricks,flatdhundo,flatx,findmyroom,housingbangalore
open out/leads.html
```

A run takes about 5 minutes. Run it again later and new flats are tagged `NEW since last run`.

## Configure

Edit `config.local.toml` (git-ignored, used automatically when present):

| Setting | What it does |
|---|---|
| `[office]` `lat`, `lon` | The point leads are ranked from. Drop a pin in Google Maps and copy it. |
| `max_distance_km` | Leads farther than this are excluded. |
| `min_rent`, `max_rent` | Monthly budget. Nothing outside it is shown. |
| `max_age_days` | Ignore older posts. |
| `[[areas]]`, `area_slugs`, `areas` | Which localities each site is searched in. |

## Sources

| Source | Access | Notes |
|---|---|---|
| NoBroker | Public search API | Owner-only site. Exact map pins. |
| MagicBricks | Search pages | Owner listings only; agents are excluded. Deposit is the site's "booking amount". |
| FlatDhundo | Public area endpoint | Reposts Facebook-group and Reddit posts. Phone and original post need a login on their site. |
| FlatX | Sitemap + listing pages | Owner/tenant marketplace. No deposit or phone on public pages. |
| FindMyRoom | "Entire house" pages | Only the newest 10 per area are public. |
| HousingBangalore | Public RSS of the Telegram channel | City-wide; includes owner WhatsApp numbers. |
| X | Logged-in browser (`househunt login`) | Optional. Free-text posts. |
| Facebook groups | Logged-in browser | Optional and fragile. |
| Reddit | Official API | Optional. Set `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET`. |

**Not supported** because they block scripts: Housing.com, 99acres, OLX, Google search.
A survey of other Bengaluru platforms is in [`reports/`](reports/).

For X or Facebook, run `uv run househunt login` once. It opens a separate Chrome profile in
`.browser-profile/` (git-ignored), where you log in yourself.

## The report

`out/leads.html` holds one table, nearest first. Click a header to sort and type under it to filter.
Number filters accept `<30000`, `15000-30000` or `25k-40k`.

- **Lead**: owner or outgoing tenant, in budget and in range.
- **Unclear broker**: no clear owner signal, or posted through a relay site or channel. Check these yourself.
- **Excluded**: shown only when you pick it in the List filter, with the reason.

Every lead lists what couldn't be verified (missing deposit, approximate location, and so on).
Failed or skipped sources are shown in red at the top and in the exit code: 1 means some
failed, 2 means some failed and nothing was found.

`out/leads.csv` and `out/leads.json` hold the same data.

## How leads are judged

- **Excluded:** rooms and flatmates, people looking for a flat, 3+ BHK, broker or brokerage
  mentions, agency-like account names, lease (lump-sum) deals, outside the budget, distance or age limits.
- **Owner signals:** "owner", "no brokerage". **Outgoing tenant signals:** "moving out", "vacating", "handover".
- **Duplicates** are merged on the same link, phone, text, or map pin with the same rent and BHK.
  The same phone across different listings is flagged as a possible broker.
- Free-text posts are parsed with patterns, so fields can be wrong. Open the listing before acting.

## Run on a schedule

```bash
HOURS=4 INTERVAL=30 ./scripts/loop.sh     # sources are read from scripts/loop_sources.txt
```

## Responsible use

- This is for personal flat hunting. Keep runs occasional; the scraper pauses between requests.
- Some sites' terms of use restrict automated access. You are responsible for how you use this.
  Automating Facebook or X can get your account rate-limited.
- Don't republish scraped listings or contact details.
- Site layouts change. When one does, that source reports `FAILED` instead of returning bad data.
  The code for each source is in `househunt/sources/`.
