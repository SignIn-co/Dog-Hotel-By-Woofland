# Woofland website

Preview: https://site.woofland.app (hidden from Google). Live site: https://www.woofland.co.nz (Wix).

- `src/build.py` makes every page. Change text, prices and links there, then run `python3 src/build.py`. Never edit the `.html` files by hand.
- `assets/site.css`, `assets/site.js`: look and behaviour. Fonts and photos are served from this repository.
- Page addresses match the live Wix site (`/dog-boarding`, `/about-woofland`, and so on) so search rankings carry over.
- `PRODUCTION` in `src/build.py` stays `False` for the preview. Set it to `True` only for the build that replaces the live site: it removes the "hide from Google" tag and adds canonical addresses.
- Booking buttons open the Wix assessment calendar (`BOOK`). When the site moves to Wix, point `BOOK`, `REGISTER` and `LOGIN` at the pages that exist there.
- The Cloudflare Worker `woofland-site-preview` serves the commit named in its `SHA` setting. Pushing alone changes nothing; update `SHA` too. The repository must stay public, because the Worker reads from it.

Brand: black `#0a0a0a`, mango yellow `#ffb81c`, cream `#fbf1e2`; Bebas Neue for headlines, DM Sans for text. The opening story plays on a first visit and again after 30 days.
