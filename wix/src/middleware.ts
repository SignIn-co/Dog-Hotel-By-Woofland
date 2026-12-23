// Old addresses go to their new page for good (301), and only the real domain may be indexed by Google.
import { defineMiddleware } from 'astro:middleware';
import routes from './generated/routes.json';

const moved = routes.moved as Record<string, string>;

export const onRequest = defineMiddleware(async (context, next) => {
  const path = decodeURIComponent(context.url.pathname).replace(/\/+$/, '').toLowerCase() || '/';
  const to = moved[path];
  if (to) return new Response(null, { status: 301, headers: { Location: to + context.url.search, 'Cache-Control': 'public, max-age=3600' } });
  const response = await next();
  const shown = context.request.headers.get('x-wix-forwarded-url');
  const host = shown && URL.canParse(shown) ? new URL(shown).hostname : context.url.hostname;
  if (!/(^|\.)woofland\.co\.nz$/.test(host)) response.headers.set('X-Robots-Tag', 'noindex, nofollow');
  return response;
});
