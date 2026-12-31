# woofland.co.nz

The live website. **The full project is on GitHub: `SignIn-co/Dog-Hotel-By-Woofland`, branch `woofland-site-preview`.** Change it there, then run `python3 src/build_wix.py` and `wix/release.sh`.

The copy that Wix keeps with each release has the pages and scripts but **not the photos** (`public/img`), because the upload has a size limit. Don't rebuild `public/` from the live site: take it from GitHub. `check-release.mjs` stops a build when a file is missing.

- `public/assets/booking.js` books the free trial, `contact.js` sends the contact form. Their source is in `src/forms/` on GitHub.
- `src/pages/api/dog-registration.ts`, `src/lib/registration.ts`, `public/assets/registration.*`: the new dog registration form.

## After every release: clear the stored pages

Wix keeps a copy of each page for up to 10 minutes (`src/layouts/Doc.astro`), and a release does **not** reliably clear it: visitors on the normal address went on getting the old page. So right after each release, call [Invalidate Cache Tags For Site](https://dev.wix.com/docs/api-reference/business-management/headless/cache-invalidation/invalidate-cache-tags-for-site) with the tag `astro-path:<path>` for every page (`/`, `/booking-pricing`, `/post/<slug>`, ... from the sitemap; at most 100 tags a call). It takes about 10 seconds.

Then check pages at their **normal address**. An address with `?c=1` behind it skips the stored copy and always looks new.
