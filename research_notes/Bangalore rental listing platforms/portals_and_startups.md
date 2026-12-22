# Bangalore rental listing portals & startups (excluding NoBroker, MagicBricks, Housing.com, 99acres)

Method note: researched 2026-12-21. Live checks were run with `curl` using a desktop-Chrome User-Agent, without logging in, from the research machine. The "live check" bullets below cite the URL that was fetched; counts are what those pages showed on 2026-12-21. Nothing was logged into and no access control was bypassed. Where an endpoint returned 401 or "login required", that is recorded as gated.

## Which platforms list whole 1-2BHK flats in HSR / BTM / Bommanahalli / Koramangala, and how (URL pattern, model, live inventory)?

### Takeaway
Two newer platforms are the most valuable additions for owner-direct and outgoing-tenant leads near HSR Sector 6. **FlatDhundo** aggregates Facebook-group and Reddit posts, and its area pages are server-rendered. **FlatX** is a Bangalore owner/tenant marketplace founded in 2025, and every listing has a sitemap entry plus schema.org JSON-LD. **bengaluru.rent** (owner pins with phone shown publicly) and **Square Yards** (large server-rendered inventory, mostly agent-posted, with an owner label) are useful secondary sources. Quikr Homes and Nestaway are thin in the target areas. CommonFloor, Makaan and PropTiger are effectively dead for this purpose.

### Cited Findings

**1. FlatDhundo — https://www.flatdhundo.in (operating, high priority)**
- Says it lists "Real homes posted in Facebook flat-hunting groups and Reddit — cleaned, deduplicated, and sorted by area. You talk to the poster directly." Site-wide it claims 50,675 homes across 10 cities and 903 areas, with no brokerage — [FlatDhundo home](https://www.flatdhundo.in/)
- Area URL pattern: `https://www.flatdhundo.in/bangalore/<area-slug>/`. Example: `/bangalore/hsr-layout/` was titled "Flats & Rooms in HSR Layout, Bangalore — 283 homes". That page reported 124 full flats (typical ₹18,000), 157 rooms and 2 PGs, with the newest post dated 20 Dec 2026 — [FlatDhundo HSR Layout](https://www.flatdhundo.in/bangalore/hsr-layout/)
- Home counts per area from its public `/search-index.json`: Bellandur 388, HSR Layout 282, Koramangala 224, BTM Layout 83, BTM 1st Stage 5, Bommanahalli 4, HSR Sector 6 2+2 (two slugs), plus other HSR sector slugs (Sector 1: 6, Sector 3: 5, Sector 7: 4) — [search-index.json](https://www.flatdhundo.in/search-index.json)
- Provenance on each card: the HSR page had 41 cards marked "Posted on Facebook" and 9 marked "Posted on Reddit". Cards show the poster's first name and post date. Duplicate posts are merged and labelled (e.g. "×2 posts merged") — [FlatDhundo HSR Layout](https://www.flatdhundo.in/bangalore/hsr-layout/)
- Card HTML carries machine-readable attributes: `data-kind` (e.g. "Room in flat"), `data-furn`, `data-rent`, `data-gender`, `data-ds` (post date), `data-bhk`, `data-mv` (move-in). Deposit appears as text. The listing permalink is `/listing/<id>/`. Photos are hosted on Backblaze B2 — [FlatDhundo HSR Layout](https://www.flatdhundo.in/bangalore/hsr-layout/)
- Unauthenticated JSON pagination endpoint `GET /api/area-page?city=bangalore&area=hsr-layout[&bhk=…&sort=…&cursor=…]` returned HTTP 200 with rendered card HTML inside JSON. The parameters were found in the page's own JS (`apiUrl()`) — [FlatDhundo HSR Layout](https://www.flatdhundo.in/bangalore/hsr-layout/)
- **Contact and original-post link are gated:** `GET /api/contact/<id>` and `GET /api/original/<id>` both returned HTTP 401 `{"error":"login required"}`. The site says login is "Sign in with Google only" — [FlatDhundo home](https://www.flatdhundo.in/)
- robots.txt sets `User-agent: * Allow: /` (it blocks only Ahrefs, Semrush, MJ12 and DotBot) and publishes `sitemap.xml`, a five-part index with lastmod 2026-12-21 — [robots.txt](https://www.flatdhundo.in/robots.txt), [sitemap.xml](https://www.flatdhundo.in/sitemap.xml)

**2. FlatX — https://www.flatx.co (operating, high priority)**
- Self-description: "India's no-brokerage rental marketplace — find verified flats, rooms, and flatmates directly from owners. Zero broker fee. Founded 2025", founding location Bengaluru. The home page tagline is "Rent Flats in Bangalore | From Owners & Tenants" — [FlatX](https://www.flatx.co/)
- Listing URL pattern: `https://www.flatx.co/rent/bengaluru/<locality-slug>/<n>bhk-flat-<locality>-<id>` for whole flats and `.../room-in-<n>bhk-...` for rooms. Locality hub: `https://www.flatx.co/rent/bengaluru/hsr-layout` (also `btm-layout`, `koramangala`, `bommanahalli`, `hsr-layout-extension`) — [FlatX sitemap](https://www.flatx.co/sitemap.xml)
- The sitemap (6 files) held 4,079 Bengaluru listing URLs, 896 of them `1bhk-flat` or `2bhk-flat` (whole flats). Whole 1/2BHK flat URLs in target localities: hsr-layout 32, hsr-layout-extension 3, hsr sectors 1/4/7 5, koramangala (incl. blocks) 30, btm-layout (incl. stages) 16, bommanahalli 2, kudlu-gate 18, bellandur 42, madiwala 1, haralur 1. The sitemap may include inactive listings, and I did not check each one — [FlatX sitemap/0-5.xml](https://www.flatx.co/sitemap/4.xml)
- Each listing page carries `RealEstateListing` + `Apartment` JSON-LD with `datePosted`, `dateModified`, price, `availability: InStock`, `numberOfBedrooms`, bathrooms and amenities. Example: 2BHK HSR Layout, ₹29,000/month, datePosted 2026-12-20 — [FlatX listing](https://www.flatx.co/rent/bengaluru/hsr-layout/2bhk-flat-hsr-layout-0722238)
- The locality list page is client-rendered (Next.js). The HSR hub page returned almost no listing text to curl — [FlatX HSR](https://www.flatx.co/rent/bengaluru/hsr-layout)
- robots.txt allows `/` but disallows `/api/`, `/login`, `/messages`, `/claim-listing`, `/*?page=` and `/*?sort=`. It has explicit sections for GPTBot, ClaudeBot and similar bots — [robots.txt](https://www.flatx.co/robots.txt)
- No owner phone number was present in the listing HTML or JSON-LD. Only FlatX's support phone appears there, so contact is presumably in-app or after login (not verified) — [FlatX listing](https://www.flatx.co/rent/bengaluru/hsr-layout/2bhk-flat-hsr-layout-0722238)
- In its own (self-interested) 2026 roundup, FlatX describes itself as "low / zero brokerage on owner listings" and "Direct owner connect, no broker chain" — [FlatX blog, 16 May 2026](https://www.flatx.co/blog/top-real-estate-websites-in-bangalore-to-rent-a-home)

**3. bengaluru.rent — https://bengaluru.rent (operating; owner phone shown publicly)**
- Describes itself as "An anonymous, crowdsourced rent map for Bangalore". It claims "300+ owner listings" and "8,400+ renters", with "No login, no signup, no app required" — [bengaluru.rent](https://bengaluru.rent/)
- How contact works: "Tap a pin marked WHOLE AVBL or ROOM AVBL … the owner's phone and email are shown right there, with no login and no fee." The site claims "about 366 live listings right now" — [bengaluru.rent FAQ](https://bengaluru.rent/questions/how-to-contact-an-owner-on-bengaluru-rent)
- Locality pages: `https://bengaluru.rent/<slug>` (`hsr-layout`, `btm-layout`, `koramangala`, `bellandur`, ...). The HSR page shows rent statistics (1BHK median ₹22,000; 2BHK median ₹37,000; 631 pins within 2 km) and says "26 whole-flat" seekers hunting. These are aggregate rents, not a listing table — [bengaluru.rent HSR](https://bengaluru.rent/hsr-layout)
- Listing pins load client-side from a Supabase edge function, `https://mpnjtkqklmwczowhodfh.supabase.co/functions/v1/get-pins`. This URL appears in the page source. I did not call it — [bengaluru.rent](https://bengaluru.rent/)
- A web search result reports the site was "built solo by Harshit Anand in April 2026". That claim comes from the site itself — [bengaluru.rent about](https://bengaluru.rent/about)

**4. Square Yards — https://www.squareyards.com (operating; mixed owner/agent; large inventory)**
- URL patterns that returned 200: `/rent/property-for-rent-in-<locality>-bangalore` (HSR: "679+"; BTM: "865+"), `/rent/2-bhk-for-rent-in-hsr-layout-bangalore` ("Showing 171 Listings, Last Updated: Dec 19, 2026"), `/rent/1-bhk-for-rent-in-hsr-layout-bangalore`, `/rent/apartments-for-rent-in-hsr-layout-bangalore`, `/rent/owner-properties-for-rent-in-bangalore` (city-wide "Without Brokerage" page) — [SY HSR](https://www.squareyards.com/rent/property-for-rent-in-hsr-layout-bangalore), [SY 2BHK HSR](https://www.squareyards.com/rent/2-bhk-for-rent-in-hsr-layout-bangalore), [SY BTM](https://www.squareyards.com/rent/property-for-rent-in-btm-layout-bangalore), [SY owner](https://www.squareyards.com/rent/owner-properties-for-rent-in-bangalore)
- These guessed patterns returned **404**: `/rent/owner-properties-for-rent-in-hsr-layout-bangalore` and `/rent/2-bhk-flats-for-rent-in-hsr-layout-bangalore`. Owner filtering at locality level therefore needs a client filter ("Posted by Owners / Partner Agents" appears in the filter UI) — [SY HSR](https://www.squareyards.com/rent/property-for-rent-in-hsr-layout-bangalore)
- Cards are server-rendered with price, BHK, furnishing, floor and the poster's name, with a "Contact Owner" vs "Contact Agent" label. On the HSR page that label read Owner on 5 cards and Agent on 21. The phone sits behind "View Number" (gated). The pages carry ~50 JSON-LD blocks — [SY HSR](https://www.squareyards.com/rent/property-for-rent-in-hsr-layout-bangalore)
- robots.txt includes `Disallow: /` lines for some agents and publishes a `rent-index.xml` sitemap — [robots.txt](https://www.squareyards.com/robots.txt)

**5. Quikr Homes — https://www.quikr.com/homes (operating; small inventory)**
- Working city URL: `https://www.quikr.com/homes/property/residential-for-rent-in-bangalore-cid_23`. Title: "433 Bangalore Residential Properties for rent". Cards are server-rendered and labelled e.g. "Individual No Brokerage". The page had only 2 HSR mentions (both a 4+BHK villa) and no BTM or Koramangala hits. Older URL shapes (`/homes/property-for-rent-in-...`) return 404 — [Quikr Homes Bangalore rent](https://www.quikr.com/homes/property/residential-for-rent-in-bangalore-cid_23)

**6. Nestaway — https://www.nestaway.com (operating; managed rentals; weak locality match)**
- URL pattern `/bangalore/houses-for-rent-in-<locality>`. The HSR page lists 1BHK/2BHK homes with deposit shown, but the cards were in BTM Layout stage, Ejipura, Whitefield, Mahadevapura, Hebbal and elsewhere, so it is not truly HSR-filtered. The site positions itself as "Flats, House, Rooms for Rent at PG prices without Brokers" — [Nestaway HSR](https://www.nestaway.com/bangalore/houses-for-rent-in-hsr-layout)
- A Deccan Herald article (older) reports it had placed over 8,000 tenants, 5,000 of them in Bengaluru — via search summary of [Deccan Herald](https://www.deccanherald.com/content/533831/rent-house-online-pay-just.html)

**7. Flent — https://www.flent.in (operating; managed, furnished, premium)**
- Bengaluru proptech offering "Thoughtfully furnished, move-in ready homes" with "Take a room or the entire house". Its homepage examples are high-end, e.g. a 4BHK in Bellandur with rooms from ₹47,000/month — [Flent](https://www.flent.in/)
- Raised ₹21 Cr pre-Series A (Jan 2026) to expand beyond Bengaluru; described as zero brokerage and minimal deposit — [YourStory Jan 2026](https://yourstory.com/2026/01/proptech-startup-flent-raises-rs-21-cr-to-expand-premium-housing-rental-platform), [Inc42](https://inc42.com/buzz/proptech-startup-flent-bags-inr-21-cr-to-launch-operations-in-mumbai-gurugram/), [Entrackr](https://entrackr.com/snippets/proptech-startup-flent-raises-25-mn-in-pre-series-a-round-10977803)
- This is operator inventory, not owner-direct, and likely above the ₹20–35k whole-flat budget (inference from the homepage prices).

**8. Houssed — https://houssed.com (operating; agent-heavy)**
- `https://houssed.com/rent/residential/listing/bangalore` reports "494 properties available". The cards seen say "Posted By Agent" (15 occurrences), with no HSR, BTM, Koramangala or Bommanahalli mentions on the first page. It has a "Rental Homes By Owner" link — [Houssed Bangalore](https://houssed.com/rent/residential/listing/bangalore)

**9. HexaHome — https://www.hexahome.in (operating; Noida-default; robots blocks listings)**
- The homepage shows rent cards (₹28k–₹50k) but defaults to Noida. robots.txt disallows `/listing/`, `/property-details/*`, `/search/*` and `/api/*` for all agents — [HexaHome](https://www.hexahome.in/), [robots.txt](https://www.hexahome.in/robots.txt)

**10. Co-living / managed (not whole-flat owner-direct): Zolo, Stanza Living, Colive**
- FlatX's roundup classifies all three as "managed co-living operator" with zero brokerage but no owner-direct listings — [FlatX blog](https://www.flatx.co/blog/top-real-estate-websites-in-bangalore-to-rent-a-home)
- `www.zolo.co` now redirects to a domain-parking page (namepros "parked") — live check of https://www.zolo.co. Stanza's `.living` domain returned a 114-byte page. Colive's homepage loads (https://www.colive.com).

**11. Classifieds: OLX, Sulekha**
- FlatX's roundup says OLX is "broker-heavy despite owner labels" and that Sulekha brokers "charge local brokerage" — [FlatX blog](https://www.flatx.co/blog/top-real-estate-websites-in-bangalore-to-rent-a-home)
- OLX: curl to `olx.in` rental category pages got no response (connection dropped, HTTP 000) on 3 attempts. This suggests anti-bot blocking at the edge — live check of https://www.olx.in/bangalore_g4058803/for-rent-houses-apartments_c1723
- Sulekha: `/properties` and `/property-for-rent/bangalore` return 404. `/real-estate/` is now a services and lead-gen directory ("Real Estate Developers/Promoters … Get free quotes"), not a rental listing portal — [Sulekha real estate](https://www.sulekha.com/real-estate/)

### Inferences
- For a lead scraper the ranking is: (1) FlatDhundo area pages + `/api/area-page`, the richest owner and outgoing-tenant source, already deduplicated; filter `data-kind` to whole flats. (2) FlatX sitemap → per-listing JSON-LD. (3) bengaluru.rent "WHOLE AVBL" pins, the only source here with a public owner phone. (4) Square Yards locality and BHK pages, keeping only "Contact Owner" cards. (5) Quikr Homes as a low-yield extra.
- FlatDhundo's contact and original-post links require Google login. A scraper can collect listing details and the poster's first name without logging in, but not phone numbers or the original FB/Reddit link. The user would have to log in manually to reveal those.

### Gaps
- FlatX owner and tenant contact mechanics were not verified (no login was attempted). Nor was the share of sitemap URLs that are still active.
- bengaluru.rent's `get-pins` endpoint was not called, so the number of WHOLE AVBL pins in HSR/BTM/Koramangala is unknown.
- Bye Broker (byebroker.in) was suggested by search as a Bangalore owner-direct site, but the live site is now a Delhi-NCR property-enquiry site with no Bangalore rentals — [ByeBroker](https://byebroker.in/)

## Are listings public without login, is the owner phone public, and is there an API, feed, sitemap or anti-bot protection?

### Takeaway
Listing details (rent, location, date) are public on FlatDhundo, FlatX, Square Yards, Quikr Homes and Nestaway. Owner phone numbers are public **only on bengaluru.rent**. They are login-gated on FlatDhundo and behind "View Number" on Square Yards. FlatX shows no owner phone in its HTML. The aggregators Mitula and Nestoria return "Access Denied", while OLX and Trovit drop non-browser connections.

### Cited Findings
- FlatDhundo: listings are public and the `/api/area-page` JSON returns HTTP 200. `/api/contact/<id>` and `/api/original/<id>` return 401 "login required". robots allows all — [FlatDhundo](https://www.flatdhundo.in/bangalore/hsr-layout/), [robots](https://www.flatdhundo.in/robots.txt)
- FlatX: sitemaps + JSON-LD are public. `/api/` is disallowed in robots. List pages are client-rendered — [robots](https://www.flatx.co/robots.txt), [listing](https://www.flatx.co/rent/bengaluru/hsr-layout/2bhk-flat-hsr-layout-0722238)
- bengaluru.rent: owner phone and email are shown without login per its FAQ. Data comes from a Supabase function — [FAQ](https://bengaluru.rent/questions/how-to-contact-an-owner-on-bengaluru-rent)
- Square Yards: server-rendered cards and JSON-LD. Phone sits behind "View Number". Sitemaps include `rent-index.xml` — [SY HSR](https://www.squareyards.com/rent/property-for-rent-in-hsr-layout-bangalore), [robots](https://www.squareyards.com/robots.txt)
- Mitula (`property.mitula.in`) and Nestoria (`nestoria.in`) both returned HTTP 401 with the body "Access Denied" to a Chrome-UA curl — live checks of https://www.mitula.in and https://www.nestoria.in
- Trovit: the homepage (`trovit.co.in`) returned 200, but the search URL `homes.trovit.co.in/...hsr layout bangalore` dropped the connection (HTTP 000) — live check
- CommonFloor: robots has multiple `Disallow: /` agent blocks — [robots](https://www.commonfloor.com/robots.txt)

### Inferences
- Mitula, Nestoria, Trovit and OLX would need a real browser session (e.g. the Claude-in-Chrome / Playwright path) rather than curl. They are low priority because they mostly re-aggregate broker portals.

### Gaps
- Rate limits for FlatDhundo `/api/area-page` and Square Yards were not tested; only single requests were made.
- Reddit is a source behind FlatDhundo, and it may be covered by another researcher. An unauthenticated `reddit.com/r/bangalore/search.json` request returned an HTML page instead of JSON, which suggests the unauthenticated JSON API is blocked. The likely route is OAuth API access (not verified).

## Which platforms are defunct, merged, or not useful in 2026?

### Takeaway
Makaan now redirects to Housing.com. CommonFloor still serves pages but has 0 HSR rentals and agent-only city listings. PropTiger has no rent section. Sulekha dropped rental listings. SmartOwner and Anarock are not rental-listing portals. Zolo's .co domain is parked.

### Cited Findings
- Makaan: `https://www.makaan.com` redirects to `https://housing.com/` (HTTP 406 to curl from Housing's bot protection) — live check of https://www.makaan.com
- PropTiger: the homepage is new-project and buy focused (₹ crore prices). `/bangalore/property-for-rent` and `/bangalore/rent` return 404 — live check of https://www.proptiger.com/
- CommonFloor: `https://www.commonfloor.com/hsr-layout-bangalore-property/for-rent` is titled "0 Properties For Rent In Hsr Layout Bangalore". The city page `https://www.commonfloor.com/bangalore/property/rent` says "2321+ Properties", but the cards sampled were all "Agent : … Contact Agent" (e.g. "Agent : Property Palette Posted : 1 day ago") — [CommonFloor HSR](https://www.commonfloor.com/hsr-layout-bangalore-property/for-rent), [CommonFloor Bangalore rent](https://www.commonfloor.com/bangalore/property/rent)
- IndiaProperty: the homepage loads, but `/property-for-rent-in-hsr-layout-bangalore` and `/rent/bangalore` redirect to `page-not-found` — live check of https://www.indiaproperty.com/
- Sulekha: rental property paths return 404, and real estate is now a services directory — [Sulekha](https://www.sulekha.com/real-estate/)
- SmartOwner: `smartowner.com` redirects to `/so/` (7 KB page). It is not a rental portal (live check only; purpose not researched further).
- Zolo: `www.zolo.co` redirects to a namepros "parked domain" page — live check
- NoBrokerHood: the homepage loads (https://www.nobrokerhood.com/). It is a society-management app; no public rental listing pages were found.

### Inferences
- Drop CommonFloor, Makaan, PropTiger, IndiaProperty, Sulekha, SmartOwner, Anarock and Zolo from the scraper.
- Keep Nestaway, Flent and Colive out of the owner-direct feed. They are operator-managed and mostly rooms.

### Gaps
- I did not verify Anarock's rental offering. Its homepage loads (https://www.anarock.com/), but I found no consumer rental listing pages.
- I did not verify whether NoBrokerHood exposes any public listings. In-app society listings, if they exist, would need a resident login, which is out of scope.
- The 2025–26 startup news sweep (YourStory, Inc42, Entrackr) surfaced only Flent. Searches found no other funded Bangalore rental-listing startups. Smaller apps may exist that the searches missed.
- Housing.com "affiliate sites" were not enumerated. Makaan is the only one confirmed to redirect.
