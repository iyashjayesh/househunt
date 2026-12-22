# Classifieds & Marketplaces for whole 1–2BHK rentals in Bangalore (HSR / BTM / Bommanahalli / Koramangala) — checked live 2026-12-20/21

Method note: every platform below was fetched live on 2026-12-20/21. I used curl with a desktop Chrome user agent, WebFetch, and, where curl was blocked, a logged-out view in a real Chrome tab (no login or sign-up). Counts are what the live pages and endpoints returned at that time. "Inference" lines are my reasoning, not something the site states.

## Q1. Which platforms exist, and what are the exact Bangalore rental search URL patterns?

### Takeaway
Only three general classifieds still carry live Bangalore rental volume: **OLX** (by far the largest), **Sulekha Property**, and, much smaller, **Quikr Homes** and **Click.in**. Craigslist Bangalore is near-empty, Locanto's rental category no longer loads, Justdial lists only agents, TimesProperty is gone, and Facebook Marketplace needs a login.

### Cited Findings
- **OLX India.** Category "For Rent: Houses & Apartments" is category id `1723`. Web URL pattern: `https://www.olx.in/<locality-slug>_g<locationId>/for-rent-houses-apartments_c1723`. Location ids come from OLX's own autocomplete endpoint `https://www.olx.in/api/locations/autocomplete?input=<text>&limit=5&lang=en`. Ids verified live: **HSR Layout 5313902, BTM Layout 5313803, Koramangala 5313995, Bommanahalli 4058810** (Bommanahalli is typed as a CITY), **Bengaluru 4058803**. Search JSON: `https://www.olx.in/api/relevance/v4/search?category=1723&location=<id>&platform=web-desktop&relaxedFilters=false&size=100&page=<n>&lang=en-IN`. The page also has BHK, budget, type (Flats/Apartments, Builder floors…), furnishing and "listed_by" filters. — [OLX HSR rent page](https://www.olx.in/hsr-layout_g5401012/for-rent-houses-apartments_c1723), checked in a logged-out Chrome tab; the id g5401012 in that URL was my guess and was wrong. The page then showed India-wide results, which is why the autocomplete ids above matter.
- **Sulekha Property.** Pattern: `https://property.sulekha.com/apartments-flats-for-rent/<locality>-bangalore`. City-wide: `https://property.sulekha.com/apartments-flats-for-rent/bangalore`, page title "1777 … Flats for Rent in Bangalore". HSR: `/apartments-flats-for-rent/hsr-layout-bangalore`, which showed "47 Results | Flats for Rent in HSR Layout, Bangalore as on Dec 20, 2026". The old URL `/apartments-flats-for-rent-only/...` redirects to `/apartments-flats-for-rent/...`. Other categories: `/individual-houses-villas-for-rent-only/`, `/individual-houses-villas-for-lease/bangalore`, and an all-India hub at `property.sulekha.com/residential-property-for-rent` with 2112 listings. — [Sulekha HSR](https://property.sulekha.com/apartments-flats-for-rent/hsr-layout-bangalore), [Sulekha Bangalore](https://property.sulekha.com/apartments-flats-for-rent/bangalore), [Sulekha rent hub](https://property.sulekha.com/residential-property-for-rent)
- **Quikr Homes.** Working pattern: `https://www.quikr.com/homes/property/residential-for-rent-in-<locality>-bangalore`. The HSR URL returned the title "433 Bangalore Residential Properties for rent", with 21 pages of about 21 listings. Results were Bangalore-wide (Bellandur ORR, Thanisandra and others), not HSR-only. The other URL I tried, `/homes/property/flats-for-rent-in-hsr-layout-bangalore-zwqxj1525412`, rendered "0" results. — [Quikr HSR rent](https://www.quikr.com/homes/property/residential-for-rent-in-hsr-layout-bangalore), [Quikr flats URL (empty)](https://www.quikr.com/homes/property/flats-for-rent-in-hsr-layout-bangalore-zwqxj1525412)
- **Click.in.** Pattern: `https://www.click.in/bangalore/houses-apartments-for-rent-ctgid41`. The category is "Houses - Apartments for Rent". Ad URLs look like `https://www.click.in/bangalore/<slug>-c41-v<id>`. The `bangalore.click.in` subdomain redirects to the homepage. — [Click.in Bangalore rentals](https://www.click.in/bangalore/houses-apartments-for-rent-ctgid41)
- **Craigslist Bangalore.** `bangalore.craigslist.org/search/apa` redirects to `https://www.craigslist.org/search/area/bangalore?cat=apa`. It held only 3 listings city-wide: a 1BHK in Rammurthy Nagar at ₹12,000, and two villas at ₹2.5–3.5 lakh. Adding `&query=hsr` returned an empty `<HTML></HTML>`. — [Craigslist Bangalore apa](https://www.craigslist.org/search/area/bangalore?cat=apa)
- **Locanto India.** `locanto.in/Bangalore/Apartments-for-Rent/301/` redirects to `locanto.org/g/Bangalore/Apartments-for-Rent/301/`. With curl that URL returned HTTP 403. In a real browser it redirected to the locanto.org homepage, and the homepage feed was mostly SEO and service-spam ads (lawyers, courses). — [Locanto](https://www.locanto.org/g/Bangalore/Apartments-for-Rent/301/)
- **Justdial.** `justdial.com/Bangalore/House-On-Rent-in-Hsr-Layout` redirects to "Residential Rental Agents in Bangalore" (`/Bangalore/House-On-Rent/nct-10192844`). It is a directory of estate agents (Mahaveer Group, CBRE, Bahri Estates…) behind "Show Number" buttons, with no individual flat listings. — [Justdial](https://www.justdial.com/Bangalore/House-On-Rent/nct-10192844)
- **TimesProperty.** `timesproperty.com` redirects to `timesofindia.indiatimes.com/real-estate`, which is a news section, so there are no listings. — [timesproperty.com redirect](https://www.timesproperty.com/)
- **Deccan Herald classifieds.** `classifieds.deccanherald.com` gave no response (curl timeout). No current online to-let section turned up in search. — [DH rental tag (news only)](https://www.deccanherald.com/tag/rental)
- **Facebook Marketplace.** Logged-out curl of `facebook.com/marketplace/bangalore/propertyrentals` returned HTTP 400 "Sorry, something went wrong". Third-party guides say category and search pages are often blocked by a login wall. — [FB marketplace URL](https://www.facebook.com/marketplace/bangalore/propertyrentals); [lilachbullock guide](https://www.lilachbullock.com/can-you-use-facebook-marketplace-without-a-facebook-account/)
- **Mygate Homes.** Residents can list flats for rent, and tenants can search nearby Mygate communities. Listings are verified in 24–48 hours, and contact details go only to verified users, all inside the app. — [Mygate Homes](https://mygate.com/homes/), [Mygate help](https://help.mygate.in/articles/128336-how-can-i-list-my-property)
- **NoBrokerHood.** The sources I found describe its in-society marketplace as mostly for goods and services (furniture, gadgets) between verified neighbours, not rentals. — [Outlook Business (sponsored news-wire)](https://www.outlookbusiness.com/spotlight/news-wire/from-gated-communities-to-connected-ones-how-india-s-premium-societies-are-becoming-hyperlocal-marketplaces)
- **Nestoria.in.** An aggregator. curl of `/hsr-layout/flat/rent` returned HTTP 401, a 13-byte body. — [Nestoria](https://www.nestoria.in/hsr-layout/flat/rent)

### Inferences
- For a scraper, use OLX as the primary classifieds source and Sulekha as a secondary one. Quikr and Click.in are low-yield extras. Skip Craigslist, Locanto, Justdial, TimesProperty and DH.
- Mygate Homes and NoBrokerHood are closed, in-app systems with no public web listing surface, so they cannot be scraped.

### Gaps
- I did not check Sulekha locality slugs for BTM, Koramangala or Bommanahalli. They probably follow `/apartments-flats-for-rent/btm-layout-bangalore`, but that is unverified.
- I could not confirm whether Quikr has a working locality filter. The locality URL returned city-wide results.
- I found no Teachers Colony location id on OLX. It is probably covered by the Koramangala and HSR ids.

## Q2. Do individual owners or tenants post there, and can owner and dealer listings be told apart?

### Takeaway
OLX, Sulekha, Quikr and Click.in all label each listing as owner or agent. On OLX the label is **self-declared and unreliable**. Among in-area 1–2BHK listings at ₹15–35k, many "Owner" or "Builder" listings are co-living or managed-rental operators, and about 43% mention brokerage words. A scraper needs its own text-based broker filter.

### Cited Findings
- **OLX.** Each ad's JSON has `parameters[key=listed_by]` (values Owner, Dealer or Builder), plus `is_business` (true/false), `user_type`, `user_id`, `user_name`, `elite_seller` and `is_kyc_verified_user`. — [OLX search API](https://www.olx.in/api/relevance/v4/search?category=1723&location=5313902), queried from a logged-out browser tab
- **OLX sample.** I pulled 600 results sorted by proximity to HSR. 281 were in HSR, BTM, Koramangala, Bommanahalli or Madiwala. Of those, **83 were 1–2BHK at ₹15k–35k**: listed_by Owner 39, Dealer 33, Builder 11. `is_business=true` on 46 of the 83. 36 of the 83 descriptions contain "broker", "brokerage" or "commission", often in "No brokerage" spam. — same endpoint, live 2026-12-21
- **OLX spam patterns seen.** Repeated "No Deposit and No Brokerage Flats near Koramangala BTM HSR – ₹22,000" ads tagged Builder or Owner. Dealer code-titles such as "A3705/HSR/Semi/2Bhk/Rent" and "ReMuh/BTM/Semi/1Bhk/Rent" carry `is_business=true`. — same endpoint
- **OLX `is_business` doesn't line up with `listed_by`.** In the HSR-proximity batch of 100, 70 had is_business=true even though 59 said listed_by=Owner. — same endpoint
- **Sulekha.** Each listing card has a "Contact Broker" or "Contact Owner" button, and the same value appears in the HTML `data-` attributes and the JSON. On the HSR page about 30 cards said Broker and about 2–4 said Owner. Some descriptions read "The owner will personally show the property". — [Sulekha HSR](https://property.sulekha.com/apartments-flats-for-rent/hsr-layout-bangalore)
- **Quikr.** Each listing in the embedded `listingData` has a `userType` field. A sample page held 20 Owner and 1 Broker. Quikr also markets "Quikr Assured" properties with "Standard Brokerage Applies". — [Quikr HSR rent](https://www.quikr.com/homes/property/residential-for-rent-in-hsr-layout-bangalore), [Quikr Homes](https://www.quikr.com/homes/)
- **Click.in.** There is a "Posted by: Owner / Agent" filter, and each card shows "Posted: … by Owner/Agent". — [Click.in Bangalore](https://www.click.in/bangalore/houses-apartments-for-rent-ctgid41)
- **Third-party view of OLX.** One vendor blog's comparison table rates OLX broker involvement as "Varies (broker-heavy)". It is a single vendor source. — [flatx.co blog](https://www.flatx.co/blog/top-real-estate-websites-in-bangalore-to-rent-a-home)

### Inferences
- A useful OLX owner heuristic is `listed_by=Owner AND is_business=false AND` no brokerage, "no deposit" or co-living keywords AND no code-style title. That would cut the 83 to roughly the low tens.
- Sulekha in HSR is mostly brokers. Expect only a few owner leads from it.

### Gaps
- I found no first-hand 2025–26 Reddit thread measuring broker spam on OLX or Quikr in Bangalore. The searches returned viral rent-price news instead.

## Q3. How many 1–2BHK rental listings are there in the target localities?

### Takeaway
OLX holds about 5,050 active Bangalore rental ads in total, and about 80 nearby 1–2BHK ads in budget, many of them stale or reposted. Sulekha has 47 flats in HSR. Quikr has about 433 rentals across all of Bangalore. Click.in and Craigslist are minimal.

### Cited Findings
- **OLX.** `metadata.total_ads` ≈ 5,043–5,076 for category 1723 whatever location id is passed. The location id changes only the proximity ordering, not the result count. `total_pages`=5 at size 100, so about 500–600 results can be reached per query. — [OLX search API](https://www.olx.in/api/relevance/v4/search?category=1723&location=4058803)
- **OLX near HSR.** 281 of the 600 nearest results are in the target localities, and 83 are 1–2BHK at ₹15–35k. Their `created_at_first` ages run from 0 days to about 3,600 days, so many are years-old ads that keep being refreshed. About 25 of the 83 were first created within the last 30 days. — same endpoint
- **Sulekha.** 1,777 flats for rent in Bangalore and 47 in HSR Layout as of Dec 20, 2026. — [Sulekha Bangalore](https://property.sulekha.com/apartments-flats-for-rent/bangalore), [Sulekha HSR](https://property.sulekha.com/apartments-flats-for-rent/hsr-layout-bangalore)
- **Quikr.** `totalListings: 433`, `totalPages: 21` across Bangalore. — [Quikr](https://www.quikr.com/homes/property/residential-for-rent-in-hsr-layout-bangalore)
- **Click.in.** The first page showed about 12 Bangalore-wide ads, all marked "Posted: 1 month ago". None were in HSR or BTM; nearby ones included Electronic City, JP Nagar and Sarjapur Road. Ad ids such as v7961728 and v8708312 look old, so the dates are suspect. — [Click.in](https://www.click.in/bangalore/houses-apartments-for-rent-ctgid41)
- **Craigslist.** 3 listings across Bangalore, none in the target area. — [Craigslist](https://www.craigslist.org/search/area/bangalore?cat=apa)

### Inferences
- Use `created_at_first`, not `created_at` or `display_date`, to decide how fresh an OLX ad is.
- OLX only exposes about 600 results per query. To go deeper, run several queries (per locality id, per BHK, per price band) and dedupe by `ad_id`.

### Gaps
- I did not test OLX's BHK and price filter parameters in the API, such as `rooms_eq` and `price_max`. Their names need confirming from the web UI's network calls.

## Q4. What is public without login? Is the phone shown? Is there an API, JSON, RSS or sitemap? Is there anti-bot blocking?

### Takeaway
OLX's JSON API is open in a real browser, but OLX blocks plain curl and WebFetch at the TLS or HTTP/2 layer, so the scraper needs a real browser (Playwright). Sulekha, Quikr and Click.in work with plain HTTP. No platform puts phone numbers in its listing data.

### Cited Findings
- **OLX blocking.** curl with a Chrome user agent got an HTTP/2 stream reset ("INTERNAL_ERROR") on `www.olx.in/`, and search URLs timed out. WebFetch timed out with "No data for 30s". `robots.txt` returned 200. In a logged-out Chrome tab both the web page and `/api/relevance/v4/search` returned 200 JSON with full price, description, `locations_resolved`, parameters (furnished, bachelors, maintenance, floor, carparking), `created_at`, `created_at_first`, `user_name` and images. — [OLX](https://www.olx.in/), checked live; the server's IP belonged to Akamai (23.11.215.33)
- **OLX phone.** The JSON has only the flags `has_phone_param` and `show_seller_phone` (true on 95–100 of 100 ads), with no number. None of the 83 target-area descriptions contained a 10-digit number. — same endpoint
- **Sulekha.** Plain curl got HTTP 200 with server-rendered HTML of about 400 KB. Listing cards have `data-addetails` attributes, there is a JSON-LD block, and a `lcfMeta` JSON blob carries filter metadata. Contact is via "Contact Owner/Broker" or "Chat" buttons, with no visible number. — [Sulekha HSR](https://property.sulekha.com/apartments-flats-for-rent/hsr-layout-bangalore)
- **Quikr.** Plain curl got 200. Listings sit in `window.listingData.data` as base64-encoded JSON, decoded with `JSON.parse(atob(...))`. Fields: `id, propertyType, price, bhk, sqft, location, localityId, lat, long1, adTitle, availableFor, seoVapUrl, userType`. There are also about 21 schema.org `Apartment` JSON-LD blocks per page. The data has no phone or posted date; "Login/Register" is required to contact. — [Quikr](https://www.quikr.com/homes/property/residential-for-rent-in-hsr-layout-bangalore)
- **Click.in.** Plain curl got 200 with server-rendered HTML. WebFetch got 403. Cards show price, BHK, type, sq ft, locality, "Posted: X ago by Owner/Agent". Contact is via "Reply to this Ad". — [Click.in](https://www.click.in/bangalore/houses-apartments-for-rent-ctgid41)
- **Craigslist.** Plain curl got 200. Static `<li class="cl-static-search-result">` items plus JSON-LD `ld_searchpage_data`. — [Craigslist](https://www.craigslist.org/search/area/bangalore?cat=apa)
- **Justdial.** Plain curl got a 14-byte `<HTML></HTML>` body, which is bot-blocked. A real browser renders the agent list with "Show Number" buttons. — [Justdial](https://www.justdial.com/Bangalore/House-On-Rent/nct-10192844)
- **Locanto.** curl got 403; a browser was redirected to the homepage. — [Locanto](https://www.locanto.org/g/Bangalore/Apartments-for-Rent/301/)
- **Facebook Marketplace.** curl got 400. Apify sells a third-party "Facebook Marketplace Property Scraper" actor, which suggests scraping needs logged-in or residential-proxy infrastructure. — [Apify actor](https://apify.com/vivid-softwares/facebook-property-scraper.md)

### Inferences
- Scraper design: **OLX** through Playwright, calling the same-origin `/api/relevance/v4/search` from inside the page context. **Sulekha, Quikr and Click.in** through plain `requests`. Store each listing's URL as the "contact" field, because phones are login-gated everywhere. Revealing them would need logging in, which is out of scope.
- I found no public API or RSS feed for any of these platforms.

### Gaps
- I did not check sitemaps (for example `olx.in/sitemap*.xml`).
- I did not test OLX rate limits under repeated in-browser API calls. About 10 calls in a row worked.

## Q5. Is each platform still operating for Bangalore rentals in 2026?

### Takeaway
Active: OLX, Sulekha, and Quikr Homes (at low volume). Dormant or stale: Click.in and Craigslist. Effectively dead for this use: Locanto rentals, TimesProperty and DH classifieds.

### Cited Findings
- **OLX.** Ads were created 0–2 days before the check (2026-12-21). OLX's 2024 "2.0" plan said it would broaden its focus to include real estate, and I found no reports of OLX India exiting real estate. In 2020 OLX denied reports that it would shut the vertical. — [OLX API live](https://www.olx.in/api/relevance/v4/search?category=1723&location=4058803); [Business Standard, OLX 2.0](https://business-standard.com/content/press-releases-ani/olx-unveils-2-0-transformation-classified-business-to-take-centre-stage-124051400588_1.html); [Inc42 2020 layoffs](https://inc42.com/buzz/olx-india-lays-off-250-employees-set-to-renew-focus-on-2-verticals)
- **Sulekha.** The page was stamped "as on Dec 20, 2026", and its ad ids run to about 1004246xxx. — [Sulekha](https://property.sulekha.com/apartments-flats-for-rent/hsr-layout-bangalore)
- **Quikr.** Image paths are dated 20261124, 20261202 and 20261216, which points to listings in Nov–Dec 2026. Volume is small: 433 across Bangalore. — [Quikr](https://www.quikr.com/homes/property/residential-for-rent-in-hsr-layout-bangalore)
- **Click.in.** Everything reads "1 month ago" on what look like old ad ids. It may be auto-bumped or stale. — [Click.in](https://www.click.in/bangalore/houses-apartments-for-rent-ctgid41)
- **TimesProperty** redirects to TOI real-estate news. — [timesproperty.com](https://www.timesproperty.com/)

### Inferences
- Classifieds alone will yield only a few dozen genuine owner leads at a time for HSR, BTM and Koramangala in the ₹20–35k range. The OLX polling cadence matters more than adding more classifieds sites.

### Gaps
- Deccan Herald classifieds: the domain timed out, so its status is unconfirmed.
- I did not verify Facebook Marketplace rental volume in Bangalore because of the login wall. The user has also said to ignore Facebook.
