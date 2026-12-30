# woofland.co.nz

The live website. **The full project is on GitHub: `SignIn-co/Dog-Hotel-By-Woofland`, branch `woofland-site-preview`.** Change it there, then run `python3 src/build_wix.py` and `wix/release.sh`.

The copy that Wix keeps with each release has the pages and scripts but **not the photos** (`public/img`), because the upload has a size limit. Don't rebuild `public/` from the live site: take it from GitHub. `check-release.mjs` stops a build when a file is missing.

- `public/assets/booking.js` books the free trial, `contact.js` sends the contact form. Their source is in `src/forms/` on GitHub.
- `src/pages/api/dog-registration.ts`, `src/lib/registration.ts`, `public/assets/registration.*`: the new dog registration form.
