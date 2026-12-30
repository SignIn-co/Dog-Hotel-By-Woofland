// @ts-check
import { defineConfig } from 'astro/config';
import wix from '@wix/astro';
import wixPages from '@wix/astro-pages';
import react from '@astrojs/react';
import wixHostingAdapter from '@wix/astro-wix-hosting-adapter';
import cacheWix from '@wix/astro-wix-hosting-adapter/cache';
import checkRelease from './check-release.mjs';

export default defineConfig({
  site: 'https://www.woofland.co.nz',
  output: 'server',
  adapter: wixHostingAdapter(),
  cache: { provider: cacheWix() },
  // Each page carries its own title, description, canonical and social tags; Wix fills in only what a page lacks.
  integrations: [wix({ htmlEmbeds: { skipStaticSeoTagsOnItemPages: true } }), wixPages(), react(), checkRelease()],
  security: { checkOrigin: false },
  image: { domains: ['static.wixstatic.com'] },
});
