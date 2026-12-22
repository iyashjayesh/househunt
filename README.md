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
uv run househunt run --only nobroker,magicbricks,flatdhundo,flatx,findmyroom,housingbangalore,ghosla,flatsdaily,zrent,flashmates,ghar4rent,werentt,makemystay,easyhousehunt
open out/leads.html
```

A run takes about 10 minutes. Run it again later and new flats are tagged `NEW since last run`.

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

Grouped by how much you can trust "owner" on that site. Every source reads public pages only.

**Owner-direct sites**: the poster listed the flat themselves.

| Source | Access | Notes |
|---|---|---|
| NoBroker | Public search API | Owner-only site. Exact map pins. |
| MagicBricks | Search pages | Owner listings only; agents are excluded. Deposit is the site's "booking amount". |
| FlatX | Sitemap + listing pages | Owner/tenant marketplace. No deposit or phone on public pages. |
| FindMyRoom | "Entire house" pages | Only the newest 10 per area are public. |
| ZRent | Sitemap + listing pages | "Verified owner" badge. Phone needs their login. |
| Ghosla | Area pages | First ~24 cards per area and BHK. No dates. Its "Tenant" tag is on nearly everything, so it's ignored. |
| Flashmates | Bangalore page data | Owner/agent label. Few listings, many over budget. |
| EasyHouseHunt | Sitemap + listing pages | Owner-direct, but very few listings. |

**Relay sites**: they repost listings from groups and channels, so "owner" is second-hand and
these leads land in **Unclear broker**.

| Source | Access | Notes |
|---|---|---|
| FlatDhundo | Public area endpoint | Facebook-group and Reddit reposts. Phone and original post need their login. |
| FlatsDaily | Sitemap + plain-text listing pages | Group reposts. Poster's words and contact need their login. |
| Ghar4Rent | Area pages only | Its robots.txt disallows listing pages, so those are linked, never fetched. |
| HousingBangalore | Public RSS of the Telegram channel | City-wide; includes owner WhatsApp numbers. |

**Rental companies**: not owners. Always **Unclear broker**; check their fees.

| Source | Access | Notes |
|---|---|---|
| WeRentt | Sitemap URLs only | No dates, so some flats may already be let. |
| MakeMyStay | Area + property pages | Mostly PGs and managed flats. |

**Social** (optional):

| Source | Access | Notes |
|---|---|---|
| X | Logged-in browser (`househunt login`) | Free-text posts. |
| Facebook groups | Logged-in browser | Fragile. |
| Reddit | Official API | Set `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET`. |

### Not included, and why

| Site | Reason |
|---|---|
| Housing.com, 99acres, OLX, RentMeUp, Google search | Block scripts (bot checks). Not worked around. |
| Instagram | Needs a login. |
| bengaluru.rent | Listings only come from a private database endpoint. |
| Gullynest | Charges a month's rent as a fee, i.e. brokerage. |
| Nestaway, Helium, Housr | Company-managed flats, not owners. |
| SquareYards | Mostly brokers. |
| Flatler, Rentora | Rooms and flatmates, not whole flats. |
| RentMyStay, Rent2Stay, serviced apartments | Short stays. |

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
