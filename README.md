# Woofland website

Preview: https://site.woofland.app (hidden from Google). Live site: https://www.woofland.co.nz (Wix).

- `src/build.py` makes every page. Change text, prices and links there, then run `python3 src/build.py`. Never edit the `.html` files by hand.
- `assets/site.css`, `assets/site.js`: look and behaviour. Fonts and photos are served from this repository.
- Page addresses match the live Wix site (`/dog-boarding`, `/about-woofland`, and so on) so search rankings carry over.
- `PRODUCTION` in `src/build.py` stays `False` for the preview. Set it to `True` only for the build that replaces the live site: it removes the "hide from Google" tag and adds canonical addresses.
- Booking buttons open the Wix assessment calendar (`BOOK`). When the site moves to Wix, point `BOOK`, `REGISTER` and `LOGIN` at the pages that exist there.
- The Cloudflare Worker `woofland-site-preview` serves the commit named in its `SHA` setting. Pushing alone changes nothing; update `SHA` too. The repository must stay public, because the Worker reads from it.

- Google rating: pages ship with `GOOGLE_RATING` and `GOOGLE_COUNT`, then show the latest reading from `/google-rating.json`. The Worker serves it from the KV key `google-rating` (`{"rating":5,"count":131,"checked":"2026-12-23"}`), refreshed weekly from the Google Business Profile connected in Wix (location `11347635295448979164`).
- Hotel quote: `assets/quote.js` holds the rules, `src/build.py` the rates. Long-stay discounts apply to the first dog only and never to the Family Suite.

Brand: black `#0a0a0a`, mango yellow `#ffb81c`, cream `#fbf1e2`; Bebas Neue for headlines, DM Sans for text. The opening story plays on a first visit and again after 30 days.

## Pages carried over from the live Wix site
- `src/more_pages.py` builds the local guides, pricing, blog, terms, contact, login, registration and careers pages.
- Their wording lives in `src/content/` (`pages.json`, `posts.json`, `seo.json`), read from the live site on 23 December 2026 with `import_live_pages.py`.
- `routes.json` lists every page and where each old address leads. The preview Worker reads it, and the launch redirects come from it.
- `sitemap.xml` is for the launch, not the preview.
