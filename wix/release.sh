#!/bin/sh
# Builds the Wix project and packs it for upload to the Wix website (Headless site id is in wix.config.json).
# check-release.mjs stops the build if a file the pages use is missing.
set -e
cd "$(dirname "$0")"
npx astro build
rm -f "$1"
zip -qr "$1" .wix dist wix.config.json package.json package-lock.json tsconfig.json astro.config.mjs check-release.mjs README.md src public/assets public/media public/_headers -x 'dist/server/.prerender/*'
