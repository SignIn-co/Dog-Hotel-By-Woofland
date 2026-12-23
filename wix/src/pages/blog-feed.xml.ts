// The blog feed at the address the old Wix site used, for feed readers and tools that follow the blog.
import type { APIRoute } from 'astro';
import { esc, list } from '../lib/blog';
const HOME = 'https://www.woofland.co.nz';
export const GET: APIRoute = async () => {
  const posts = await list();
  if (!posts) return new Response('The blog feed is not available right now.', { status: 503, headers: { 'Retry-After': '600' } });
  const items = posts.slice(0, 20).map((p) => {
    const url = `${HOME}/post/${encodeURIComponent(p.slug)}`;
    return `<item><title>${esc(p.title)}</title><link>${url}</link><guid isPermaLink="true">${url}</guid><description>${esc(p.excerpt)}</description><pubDate>${new Date(p.firstPublishedDate).toUTCString()}</pubDate></item>`;
  });
  return new Response(`<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>Woofland Blog</title><link>${HOME}/blog</link><description>Dog care, daycare and boarding advice from Woofland Dog Daycare &amp; Hotel in Auckland.</description><language>en-nz</language><atom:link href="${HOME}/blog-feed.xml" rel="self" type="application/rss+xml"/>${items.join('')}</channel></rss>`, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8', 'Cache-Control': 'public, max-age=3600' } });
};
