# Social and community channels for owner or outgoing-tenant 1–2BHK rentals in Bangalore (excluding Facebook and X)

Method note: research done on 2026-12-21 with web search plus direct HTTP probes (curl with a desktop browser User-Agent and no login). I did not join any groups or log in. Phone numbers seen in posts were redacted and are not recorded here. **Several directory and discovery sources were blocked (HTTP 403).** These are listed under Gaps, so coverage of Telegram and WhatsApp is incomplete. This is not a complete census.

## Telegram channels and groups

### Takeaway
I confirmed one high-value channel that a scraper can read today without logging in: **t.me/s/HousingBangalore ("Flat And Flatmates Bangalore", 26.4K subscribers, about 15–20 posts a week, active as of 2026-12-20)**. It has a full public web preview and a mirror Blogger site with an RSS feed. Most other candidate handles are dead, are groups with no web preview, or do not exist. TGStat and Telemetr directory searches returned 403, so I could not discover channels systematically.

### Cited Findings
- **@HousingBangalore, "Flat And Flatmates Bangalore":** public channel with a working web preview at t.me/s/HousingBangalore. A probe on 2026-12-21 returned HTTP 200 and reported "26.4K subscribers, 1.16K links". The latest post was dated 2026-12-20, and 20 posts appeared between 2026-12-12 and 2026-12-20, which is about 15–20 a week. — [t.me/s/HousingBangalore](https://t.me/s/HousingBangalore)
  - **Content mix:** whole-flat rentals, plus flatmate and room posts. Recent examples are a 2BHK fully furnished flat in HSR Layout Sector 1 near Bellandur Police Station, a 1BHK in HBR Layout, a 1BHK in KR Puram, a 2BHK in Whitefield, a 3BHK on Sarjapur Road, and a male flatmate in Koramangala. Each post is headed "NO BROKERAGE!! BROKERS/AGENTS WILL BE BLOCKED!!" and carries an "OWNER WHATSAPP" wa.me link and a link to housingbangalore.com or YouTube. — [t.me/s/HousingBangalore](https://t.me/s/HousingBangalore)
  - **Older posts:** search engines index paginated archive pages such as `?before=6904` and `?before=2963`, so history can be crawled by message ID. — [t.me/s/HousingBangalore?before=6904](https://t.me/s/HousingBangalore?before=6904), [t.me/s/housingbangalore?before=2963](https://t.me/s/housingbangalore?before=2963)
  - **Broker risk:** brokerage-free status is self-declared. A web-search summary also noted that nothing on the channel verifies the "brokers blocked" claim. — [search summary of t.me/s/HousingBangalore pages](https://t.me/s/HousingBangalore?before=5698)
- **Mirror site, housingbangalore.com:** a Blogger site whose page title advertises a single WhatsApp contact for the operator. It publishes the same listings as the channel. The RSS feed `https://www.housingbangalore.com/feeds/posts/default?alt=rss` returned HTTP 200 with `<generator>Blogger`. robots.txt disallows `/search`, `/label/` and `/tag/`, allows everything else, and lists a sitemap at `/atom.xml?...max-results=500`. — [housingbangalore.com RSS](https://www.housingbangalore.com/feeds/posts/default?alt=rss), [robots.txt](https://www.housingbangalore.com/robots.txt)
- **@bangalorehousing, "Real Estate Bangalore":** 5.54K subscribers, with a web preview (HTTP 200). There were about 11 posts from 2026-12-03 to 2026-12-19, about 4–5 a week. Recent posts are mostly **sales** (flats, plots, a 6BHK house) and one contractor ad. It appears to belong to the same operator, since posts link to housingbangalore.com. It is a low-value source for rentals. — [t.me/s/bangalorehousing](https://t.me/s/bangalorehousing)
- **@bangalore_flatmates, "Bangalore Flatmates":** 12 subscribers, last post 2019-11-25. **Dead.** — [t.me/s/bangalore_flatmates](https://t.me/s/bangalore_flatmates)
- **@BangaloreFlatmates:** t.me/BangaloreFlatmates shows about 1,167 members and 8 online. t.me/s/ redirects (302), which means it is a **group with no public web preview**, so it cannot be read without joining. — [t.me/BangaloreFlatmates](https://t.me/BangaloreFlatmates)
- **Handles with no public preview (302):** flatandflatmatesbangalore (4 subscribers), flatmatesbangalore (5 members), bangaloreflats, flatsinbangalore, bangalore_flats, hsrlayoutflats, hsrflats, bangalorerentals, bengalururentals, koramangalaflats, btmlayoutflats, rentinbangalore, flatsandflatmatesbangalore, nobrokerbangalore. Each is either a tiny group or has no channel. — direct probes of `https://t.me/s/<handle>` on 2026-12-21

### Inferences
- For a scraper, t.me/s/HousingBangalore is the best Telegram target. It works with plain HTTP GET and HTML parsing, needs no login or API key, and supports pagination with `?before=<msg_id>`. Its RSS mirror is cleaner still. HSR, Koramangala and BTM posts are a minority of its city-wide feed, so keyword filters for location and "BHK", plus filters to drop flatmate, room and sale posts, are essential.
- The channel looks like a single-operator relay of owner-submitted listings and not an open community. "No brokerage" should be treated as unverified, and posts should stay in an "unclear broker involvement" bucket until checked.
- Telegram groups, as opposed to channels, are where peer-to-peer flatmate and handover posts usually live. Reading them programmatically requires an MTProto user session (Telethon or Pyrogram) **and joining the group**. That is outside this brief's no-join constraint and needs the user's decision.

### Gaps
- TGStat (`tgstat.com/search`) and Telemetr (`telemetr.io/en/channels?search=`) both returned **HTTP 403** to automated requests, so I could not enumerate other Bangalore rental channels. A manual browser search on those directories is still needed.
- I found no HSR-specific, BTM-specific or Koramangala-specific Telegram channel with a public preview. Absence is not proven, since only guessed handles were probed.
- I did not find a citable source for Telegram's ToS position on scraping t.me/s previews.

## Reddit

### Takeaway
**r/BangaloreFlatsRental** exists and carries flat-hunting requests and some listings. r/bangalore and r/bengaluru are the big city subreddits. **Reddit now blocks anonymous scraping:** `.json` returned 403, `old.reddit.com` showed a "blocked by network security, please login" page, and RSS returned 404/429. A scraper therefore needs the official OAuth Data API, which is free for low volume at about 100 queries per minute per client ID.

### Cited Findings
- **r/BangaloreFlatsRental:** a Redlib mirror snapshot shows requests and listings such as "Any flats near hsr or bellandur", a 2BHK near JP Nagar or Whitefield, and a flatmate search in Rajajinagar. — [Redlib mirror of r/BangaloreFlatsRental](https://redlib.belloworld.it/r/bangaloreflatsrental). The mirror returned HTTP 502 when I probed it on 2026-12-21, so I could not measure current activity.
- **r/BangaloreRentals:** web search did not confirm this subreddit exists. — [search summary](https://redlib.belloworld.it/r/bangaloreflatsrental)
- **Anonymous access blocked:** on 2026-12-21, `https://www.reddit.com/r/<sub>/about.json` returned 403 for every subreddit tried (BangaloreFlatsRental, bangalore, bengaluru, HSRLayout and others). `old.reddit.com/r/BangaloreFlatsRental/new/` returned a login page containing the text "blocked by network security. Please try to login with your Reddit account". `/new/.rss` returned 404, and `search.rss` returned 429. — direct probes
- **Free OAuth tier:** 100 queries per minute per OAuth client ID, averaged over 10 minutes. Non-OAuth access is limited to 10 queries per minute, per Reddit's 2023 announcement as reported. — [Zuplo guide](https://zuplo.com/blog/2024/10/01/reddit-api-guide), [Data365](https://data365.co/blog/reddit-api-limits). One secondary source claims unauthenticated access was blocked from 30 May 2026, which matches my probes but is unconfirmed by Reddit. — [Activepieces 2026](https://www.activepieces.com/blog/reddit-api-access-in-2026-how-to-get-started)
- **Rent discussion on r/bangalore:** Reddit is used to discuss Bangalore rents and landlord problems, for example a viral BTM Layout deposit dispute. These are discussion threads, not listings. — [Deccan Herald](https://www.deccanherald.com/india/karnataka/bengaluru/bengaluru-security-deposit-scam-landlord-vanishes-without-returning-deposit-to-tenant-3775530), [Outlook Money](https://www.outlookmoney.com/invest/reddit-user-expresses-frustration-over-bengaluru-2bhk-flat-at-rs-70000month-rent-rs-5-lakh-deposit)

### Inferences
- Scraper plan: register a Reddit "script" app, which needs the user's Reddit account, then use PRAW to call `subreddit.search("1bhk OR 2bhk hsr", sort="new")` across r/BangaloreFlatsRental, r/bangalore and r/bengaluru. Volume is low, and many posts are *seekers* rather than *listers*, so a classifier is needed to separate "available" posts from "looking for" posts.

### Gaps
- I could not get subscriber counts, posting rate, or subreddit rules on rental posts (for example whether r/bangalore restricts them to a megathread), because every Reddit endpoint was blocked and search found no rule pages.

## Professional and anonymous workplace communities (Fishbowl, Blind, LinkedIn)

### Takeaway
**Fishbowl** has a dedicated "Rentals in Bangalore" bowl and a "Flat and Flatmates – Bangalore" section where tech employees post handovers and requests, including HSR ones. **Blind** has many Bangalore flat threads, but they are mostly advice. **LinkedIn** content search is login-walled. None of the three can be scraped cleanly without logging in.

### Cited Findings
- **Fishbowl:** the bowl `fishbowlapp.com/bowl/rentals-in-bangalore` exists, and indexed posts include "looking for 1bhk or a room in 2bhk/3bhk in/around HSR Layout sector 2" and "one room in 2bhk flat will be available from June 1st week". — [Fishbowl bowl](https://www.fishbowlapp.com/bowl/rentals-in-bangalore/2), [HSR post](https://www.fishbowlapp.com/post/hello-guys-im-looking-for-1bhk-or-a-room-in-2bhk3bhk-inaround-hsr-layout-sector-2-budget-is-around-12-15k-max-any-leads-will), [handover post](https://www.fishbowlapp.com/post/hello-all-one-room-in-2bhk-flat-will-be-available-from-june-1st-week-its-a-standalone-apartment-located-behind-shivoham). A direct probe of the bowl page on 2026-12-21 returned **HTTP 403**.
- **Blind:** threads include "how are you guys finding rented flats", "best way to look for flats in bangalore" and "anyone looking for a flatmate in bangalore". In one thread, commenters point to the "Flat and Flatmates Bangalore" Facebook group and call it hit-or-miss. — [Blind thread](https://www.teamblind.com/post/bangalore-how-are-you-guys-finding-rented-flats-gqvedquf), [Blind thread](https://www.teamblind.com/post/best-way-to-look-for-flats-in-bangalore-2hg7lavs), [Blind search](https://www.teamblind.com/search/flatmate). The search page returned HTTP 200, but the indexed pages were mostly navigation.
- **LinkedIn:** fetching `linkedin.com/search/results/content/?keywords=1bhk hsr` without login returned a page with "Sign in" and "Join now" walls. Search results contain no posts. — direct probe 2026-12-21
- **Viral "LinkedIn profile needed" story:** media coverage says Bengaluru landlords ask for LinkedIn profiles, which shows how LinkedIn sits in the rental culture, not that it is a listing channel. — [Free Press Journal](https://www.freepressjournal.in/amp/viral/home-hunting-scenes-in-bengaluru-viral-tweet-suggests-youll-need-linkedin-profile-interview-skills-more)

### Inferences
- Fishbowl is the most relevant of the three for outgoing-tenant handovers among tech workers near HSR, but it is a mix of rooms and whole flats, and it blocks bots (403). It suits a logged-in browser session in Claude in Chrome rather than an HTTP scraper.
- LinkedIn posts can sometimes be found through web search with `site:linkedin.com/posts "1BHK" "HSR"`, but that is search-engine-dependent and sparse.

### Gaps
- I could not measure posting rates for Fishbowl or Blind, because Fishbowl returned 403 and Blind's pages were mostly navigation.
- I found no verified LinkedIn group for Bangalore rentals.

## Instagram, Threads, WhatsApp, Discord, Nextdoor-style apps and Google Groups

### Takeaway
Instagram hashtag pages and Threads search are **login-walled for anonymous requests**. The official Instagram Graph API caps hashtag queries at **30 unique hashtags per rolling 7 days per Business or Creator account**. I found **no publicly listed WhatsApp communities, Discord servers, Google Groups or Nextdoor-style apps** for HSR, BTM or Koramangala rentals. WhatsApp is used mainly as the *contact* channel in Telegram posts, not as a scrapable source.

### Cited Findings
- **Instagram:** `instagram.com/explore/tags/hsrlayoutrent/` served the logged-out shell, with `PolarisLoggedOutAuthFormDialog` and similar components, and no post data. — direct probe 2026-12-21
- **Instagram Graph API:** "You can query a maximum of 30 unique hashtags on behalf of an Instagram Business or Creator Account within a rolling, 7 day period." Requesting the top_media or recent_media edges counts as a query. — [Meta Hashtag Search docs](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/hashtag-search), [IG Hashtag Recent Media](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-hashtag/recent-media)
- **Threads:** `threads.net/search?q=hsr flat` returned a page with login prompts and no indexed results. — direct probe 2026-12-21
- **WhatsApp and Telegram groups as a channel:** secondary guides say Bangalore house-hunters use WhatsApp, Telegram and Facebook community groups, and warn that they have no identity checks and attract advance-fee scams. FlatX, which sells a competing product, is the main source for this. — [FlatX blog](https://www.flatx.co/blog/best-way-to-find-a-flatmate-in-bangalore-without-a-broker), [OneCityProperty](https://www.onecityproperty.com/news/apartments-for-rent-near-you-in-bangalore), [Housystan](https://housystan.com/blog/no-brokerage-house-for-rent-in-bangalore)
- **Nextdoor:** `nextdoor.co.in` did not resolve (curl code 000). — direct probe 2026-12-21

### Inferences
- WhatsApp communities are invite-only and have no public API for reading groups, so they are not scrapable within the constraints. The only route is the user manually exporting chats from groups they already belong to.
- Instagram is low-yield for owner listings, since rental hashtags tend to be broker-run accounts, and the API's 30-hashtag cap plus the Business-account requirement make it poor value. I could not verify this broker-dominance claim directly, so it remains unverified.

### Gaps
- I found no named WhatsApp communities, Discord servers, Slack workspaces or Google Groups for these localities. These are often private resident-association groups, and none were publicly indexed.
- Company-internal housing boards, such as those at large tech employers, are private by design and were not investigated.

## Adjacent owner-direct community sites surfaced during research (scraper-friendly)

### Takeaway
Two small Bangalore-specific owner and tenant sites came up that are **open to crawlers**: **bengaluru.rent** and **FlatX**. A peer researcher covering listing portals may also capture them, but both are relevant because they target owners and outgoing tenants at zero brokerage.

### Cited Findings
- **bengaluru.rent:** describes itself as "Flats & houses for rent... listed by owners — ₹0 brokerage", with a live map of "300+ owner listings" and "8,400+" crowdsourced rents, plus flatmate matching. It needs "No login, no signup", the page says "Updated 22 October 2026", and robots.txt allows all crawlers, including AI bots. — [bengaluru.rent](https://bengaluru.rent/), [robots.txt](https://bengaluru.rent/robots.txt)
- **FlatX (flatx.co):** "Find flats, rooms and flatmates for rent in Bangalore directly from owners and existing tenants. Browse 1BHK, 2BHK and 3BHK homes with zero brokerage." robots.txt allows everything except `/api/`, login, profile and messages paths. — [flatx.co](https://www.flatx.co/), [robots.txt](https://www.flatx.co/robots.txt)

### Inferences
- Both suit HTTP scraping. Check per-listing pages for structured data such as JSON-LD before writing HTML parsers.

### Gaps
- I did not measure listing counts for HSR, BTM or Koramangala, or how fresh listings are, on either site.

## Scraper feasibility summary (from the findings above)

### Takeaway
Ranked by yield and ease of scraping without a login:
1. t.me/s/HousingBangalore or its Blogger RSS feed: public, active, about 15–20 posts a week.
2. bengaluru.rent and FlatX: public and crawler-allowed.
3. Reddit: needs OAuth app credentials from the user.
4. Fishbowl, Blind and LinkedIn: login or bot-blocked, so a manual browser session only.
5. Instagram and Threads: login-walled, and the Graph API is capped at 30 hashtags a week.
6. WhatsApp groups, Telegram groups and Discord: private and require joining, which is outside the brief.

### Cited Findings
- See the per-section citations above. Every access status (200, 302, 403, 404, 429, login wall) comes from direct probes on 2026-12-21.

### Inferences
- The broker filter must be heuristic everywhere. No channel verifies owner status. The HousingBangalore operator relays posts under a self-declared "NO BROKERAGE" banner.

### Gaps
- I found no reliable data on what share of each channel's posts come from brokers.
