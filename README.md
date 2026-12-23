# Woofland website

Live site: https://www.woofland.co.nz, running on Wix since 23 December 2026 from the `wix/` folder. Copy for trying things out: https://site.woofland.app (hidden from Google).

- `src/build.py` makes every page. Change text, prices and links there, then run `python3 src/build.py`. Never edit the `.html` files by hand.
- `assets/site.css`, `assets/site.js`: look and behaviour. Fonts and photos are served from this repository.
- Page addresses match the live Wix site (`/dog-boarding`, `/about-woofland`, and so on) so search rankings carry over.
- `src/build_wix.py` makes the live version of the same pages (visible to Google, canonical addresses, booking page on the site itself). `src/build.py` alone makes the site.woofland.app copy, which stays hidden from Google.
- site.woofland.app must stay up: the live site reads the weekly Google rating from it.
- The Cloudflare Worker `woofland-site-preview` serves the commit named in its `SHA` setting. Pushing alone changes nothing; update `SHA` too. The repository must stay public, because the Worker reads from it.

- Google rating: pages ship with `GOOGLE_RATING` and `GOOGLE_COUNT`, then show the latest reading from `/google-rating.json`. The Worker serves it from the KV key `google-rating` (`{"rating":5,"count":131,"checked":"2026-12-23"}`), refreshed weekly from the Google Business Profile connected in Wix (location `11347635295448979164`).
- Hotel quote: `assets/quote.js` holds the rules, `src/build.py` the rates. Long-stay discounts apply to the first dog only and never to the Family Suite.

Brand: black `#0a0a0a`, mango yellow `#ffb81c`, cream `#fbf1e2`; Bebas Neue for headlines, DM Sans for text. The opening story plays on a first visit and again after 30 days.

## Pages carried over from the live Wix site
- `src/more_pages.py` builds the local guides, pricing, blog, terms, contact, login, registration and careers pages.
- Their wording lives in `src/content/` (`pages.json`, `posts.json`, `seo.json`), read from the live site on 23 December 2026 with `import_live_pages.py`.
- `routes.json` lists every page and where each old address leads. The preview Worker reads it, and the launch redirects come from it.
- `sitemap.xml` is for the launch, not the preview.

## The Wix website (wix/)

`python3 src/build_wix.py` writes the same pages into `wix/`, a Wix Headless (Astro) project, with real addresses for Google, the
booking page, the contact form and 301 redirects for old addresses. `wix/release.sh /path/to/build.zip` builds and packs it. Uploading the
zip to the site in `wix/wix.config.json` changes the live website straight away.

- The live site is `9e15d9eb-937f-43cd-b27c-cfb1fb827700`. To try a change first, put the preview site's ids in `wix/wix.config.json`
  (site `d5c30296-7d31-4ed1-8863-bab7f76f06ef`, app `290f2bac-9bcd-44fc-b0f3-3b4560102219`), release there, then put the live ids back.
  `wix/src/middleware.ts` hides only Wix's own preview addresses from Google, never woofland.co.nz.
- The old design: a copy is in the Wix account as "BACKUP Woofland old site 23 Dec 2026". "Switch back" in the site's Headless Settings
  brings it back, and removes this version from Wix (it stays here).
- Wix makes the site's `robots.txt` and `sitemap.xml` itself. `/blog-feed.xml` is the blog feed at its old address.
- Free trial bookings (`assets/booking.js`) go into the Wix Bookings calendar. The page reports them as a Wix `Purchase` of a `SERVICE`,
  which Wix turns into GA4's `schedule` event. Google Ads counts exactly that as "Assessment booked (website)". A plain `Schedule` event
  reaches Meta but not Google, so don't change it.
- Contact messages go to the Wix form "Website contact form" (`61663ef0-6029-41b6-85e8-4b44650febc2`) and send a `Lead` event.
- GA4, Tag Manager, Meta, TikTok and OpenAI tracking are set up in the Wix dashboard and load by themselves. Never add them to the pages too.
- Blog posts written or edited in Wix show up by themselves (`wix/src/lib/blog.ts`).
