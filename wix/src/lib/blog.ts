// The blog. Posts live in the Wix dashboard. The posts that existed when the new design was made were laid out by hand
// (src/generated/html/post); a post written or edited in Wix after that is laid out here from its Wix content.
import { httpClient } from '@wix/essentials';
import local from '../generated/blog.json';

type Raw = Record<string, any>;
const API = 'https://www.wixapis.com/blog/v3';
const known = local.posts as Record<string, { last: string; first: string; card: string }>;
const localCategories = local.categories as Record<string, { label: string; slug: string }>;
const pages = import.meta.glob('../generated/html/**/*.html', { query: '?raw', import: 'default' }) as Record<string, () => Promise<string>>;

export const page = async (name: string): Promise<string | null> => (await pages[`../generated/html/${name}.html`]?.()) ?? null;
export const esc = (t: unknown) => String(t ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const put = (doc: string, values: Record<string, string>) => doc.replace(/%%(\w+)%%/g, (m, k) => values[k] ?? m);
const newer = (a?: string, b?: string) => !!a && !!b && Date.parse(a) > Date.parse(b) + 1000;

async function call(path: string, init: { method: string; body?: unknown }): Promise<{ status: number; data: Raw | null }> {
  const res = await httpClient.fetchWithAuth(API + path, { method: init.method, headers: { 'Content-Type': 'application/json' }, ...(init.body ? { body: JSON.stringify(init.body) } : {}) });
  return { status: res.status, data: res.ok ? await res.json() : null };
}

/** Every published post, newest first; null when Wix can't be reached, so the page can fall back to the stored posts. */
export async function list(): Promise<Raw[] | null> {
  try {
    const { data } = await call('/posts/query', { method: 'POST', body: { query: { sort: [{ fieldName: 'firstPublishedDate', order: 'DESC' }], paging: { limit: 100 } } } });
    return data?.posts?.length ? data.posts : null;
  } catch { return null; }
}
async function categories(): Promise<Record<string, { label: string; slug: string }>> {
  try {
    const { data } = await call('/categories/query', { method: 'POST', body: { query: { paging: { limit: 100 } } } });
    return Object.fromEntries((data?.categories ?? []).map((c: Raw) => [c.id, { label: c.label, slug: c.slug }]));
  } catch { return localCategories; }
}

const mediaId = (src: Raw | string | undefined) => { const v = typeof src === 'string' ? src : src?.id || src?.url || ''; return String(v).split('/media/').pop()!.split('/')[0]; };
const wixImage = (id: string, w: number, h: number, fit = false) => `https://static.wixstatic.com/media/${id}/v1/${fit ? 'fit' : 'fill'}/w_${w},h_${h},al_c,q_82,enc_avif,quality_auto/${id}`;
const cover = (p: Raw) => p.media?.wixMedia?.image ?? p.media?.wixMedia?.videoV2?.posters?.[0] ?? null;
const date = (iso: string) => new Intl.DateTimeFormat('en-NZ', { timeZone: 'Pacific/Auckland', day: 'numeric', month: 'long', year: 'numeric' }).format(new Date(iso));

function card(p: Raw, cats: Record<string, { label: string; slug: string }>): string {
  const mine = known[p.slug];
  if (mine && !newer(p.lastPublishedDate, mine.last)) return mine.card;
  const c = (p.categoryIds ?? []).map((id: string) => cats[id]).find(Boolean), image = cover(p);
  return `<article class="bcard"><a href="/post/${encodeURIComponent(p.slug)}">${image ? `<img src="${wixImage(mediaId(image), 720, 405)}" width="720" height="405" alt="" loading="lazy">` : ''}<span class="k">${esc(c?.label ?? 'Woofland')}</span><h2>${esc(p.title)}</h2><p>${esc(p.excerpt)}</p><time datetime="${p.firstPublishedDate.slice(0, 10)}">${date(p.firstPublishedDate)}</time></a></article>`;
}
const fill = (doc: string, cards: string[]) => { const at = doc.indexOf('<div class="bgrid">') + 19; return doc.slice(0, at) + cards.join('') + doc.slice(doc.indexOf('</div></div></section>', at)); };

export async function blogIndex(): Promise<string> {
  const doc = (await page('blog'))!, posts = await list();
  if (!posts) return doc;
  const cats = await categories();
  return fill(doc, posts.map((p, i) => (i < 3 ? card(p, cats).replace(' loading="lazy"', '') : card(p, cats))));
}

export async function categoryPage(slug: string): Promise<string | null> {
  const [doc, posts, cats] = await Promise.all([page('blog/categories/' + slug), list(), categories()]);
  if (!posts) return doc;
  const id = Object.keys(cats).find((k) => cats[k].slug === slug);
  if (!id) return doc;
  const label = cats[id].label, own = posts.filter((p) => p.categoryIds?.includes(id));
  const frame = doc ?? put((await page('_category'))!, { LABEL: esc(label), LOWER: esc(label.toLowerCase()) }).replaceAll('/_category', '/blog/categories/' + encodeURIComponent(slug));
  return fill(frame, own.map((p) => card(p, cats)));
}

/** The stored page while the post is unchanged in Wix, a freshly laid out one when it is new or edited, null when it doesn't exist. */
export async function postPage(slug: string, always = false): Promise<string | null> {
  const [stored, answer] = await Promise.all([page('post/' + slug), call(`/posts/slugs/${encodeURIComponent(slug)}?fieldsets=RICH_CONTENT&fieldsets=SEO`, { method: 'GET' }).catch(() => ({ status: 0, data: null }))]);
  const post = answer.data?.post;
  if (!post) return answer.status === 404 ? null : stored;
  if (stored && !always && !newer(post.lastPublishedDate, known[slug]?.last)) return stored;
  const [cats, all] = await Promise.all([categories(), list()]);
  const c = (post.categoryIds ?? []).map((id: string) => cats[id]).find(Boolean), image = cover(post);
  const others = (all ?? []).filter((p) => p.slug !== slug);
  const near = [...others.filter((p) => p.categoryIds?.some((x: string) => post.categoryIds?.includes(x))), ...others].filter((p, i, a) => a.indexOf(p) === i).slice(0, 3);
  const tag = (name: string) => post.seoData?.tags?.find((t: Raw) => (name === 'title' ? t.type === 'title' : t.props?.name === 'description')), title = tag('title')?.children || `${post.title} | Woofland`, desc = tag('description')?.props?.content || post.excerpt;
  const share = image ? wixImage(mediaId(image), 1200, 630) : '';
  const facts = { '@context': 'https://schema.org', '@type': 'BlogPosting', headline: post.title, description: desc, ...(share ? { image: share } : {}), datePublished: post.firstPublishedDate, dateModified: post.lastPublishedDate, mainEntityOfPage: 'https://www.woofland.co.nz/post/' + slug, author: { '@type': 'Organization', name: 'Woofland Dog Daycare & Hotel', url: 'https://www.woofland.co.nz/' }, publisher: { '@id': 'https://www.woofland.co.nz/#business' } };
  let doc = put((await page('_post'))!, {
    DESC: esc(desc), CAT: c ? ` / <a href="/blog/categories/${esc(c.slug)}">${esc(c.label)}</a>` : '', ISO: post.firstPublishedDate.slice(0, 10), DATE: date(post.firstPublishedDate), MIN: String(post.minutesToRead || 1),
    COVER: image ? `<img class="cover" src="${wixImage(mediaId(image), 1280, 720)}" width="1280" height="720" alt="${esc(image.altText)}" fetchpriority="high">` : '',
    BODY: body(post.richContent?.nodes ?? [], image && mediaId(image)) + `<script type="application/ld+json">${JSON.stringify(facts).replaceAll('</', '<\\/')}</script>`,
    NEAR: near.map((p) => card(p, cats)).join(''),
  });
  const headEnd = doc.indexOf('</head>');
  let head = doc.slice(0, headEnd).replaceAll('%%TITLE%%', esc(title)).replace('content="website"', 'content="article"');
  if (share) head = head.replaceAll('https://www.woofland.co.nz/img/share.jpg"', share + '"');
  doc = head + doc.slice(headEnd).replaceAll('%%TITLE%%', esc(post.title));
  return doc.replaceAll('/_post', '/post/' + encodeURIComponent(slug));
}

// ---- Wix's post content -> the design's own markup --------------------------------------------------
const href = (link: Raw | undefined) => { let u = String(link?.url ?? '').trim(); if (/^[\w-]+(\.[\w-]+)+([/?#]|$)/.test(u)) u = 'https://' + u; return /^(https?:|mailto:|tel:|\/|#)/i.test(u) ? esc(u.replace(/^https?:\/\/(www\.)?woofland\.co\.nz(?=\/|$)/i, '') || '/') : ''; };
function text(n: Raw): string {
  if (n.type !== 'TEXT') return '';
  let out = esc(n.textData?.text).replace(/\n/g, '<br>');
  const has = (t: string) => n.textData?.decorations?.find((d: Raw) => d.type === t);
  if (!out.trim()) return out;
  const bold = has('BOLD');
  if (bold && (bold.fontWeightValue ?? 700) >= 600) out = `<strong>${out}</strong>`;
  if (has('ITALIC')) out = `<em>${out}</em>`;
  const link = href(has('LINK')?.linkData?.link);
  return link ? `<a href="${link}">${out}</a>` : out;
}
function body(nodes: Raw[], coverId?: string | null): string {
  let level = 1, first = true;
  const inline = (n: Raw) => (n.nodes ?? []).map(text).join('');
  const picture = (image: Raw, alt: string, caption: string) => {
    const id = mediaId(image?.src ?? image?.media?.src ?? image);
    if (!id) return '';
    if (first && id === coverId) { first = false; return ''; }
    first = false;
    const w0 = image.width ?? 1200, h0 = image.height ?? 900, s = Math.min(1, 1200 / Math.max(w0, h0)), w = Math.round(w0 * s), h = Math.round(h0 * s);
    return `<figure${h > w ? ' class="tall"' : ''}><img src="${wixImage(id, w, h, true)}" width="${w}" height="${h}" alt="${esc(alt)}" loading="lazy">${caption ? `<figcaption>${caption}</figcaption>` : ''}</figure>`;
  };
  const each = (list: Raw[] | undefined): string => (list ?? []).map(one).join('');
  const one = (n: Raw): string => {
    switch (n.type) {
      case 'PARAGRAPH': { const t = inline(n); return t.trim() ? `<p>${t}</p>` : ''; }
      case 'HEADING': { const t = inline(n); if (!t.trim()) return ''; level = Math.min(Math.max(n.headingData?.level ?? 2, 2), level + 1, 4); return `<h${level}>${t}</h${level}>`; }
      case 'BULLETED_LIST': return `<ul>${each(n.nodes)}</ul>`;
      case 'ORDERED_LIST': return `<ol>${each(n.nodes)}</ol>`;
      case 'LIST_ITEM': return `<li>${each(n.nodes)}</li>`;
      case 'BLOCKQUOTE': return `<blockquote>${each(n.nodes)}</blockquote>`;
      case 'DIVIDER': return '<hr>';
      case 'IMAGE': return picture(n.imageData?.image, n.imageData?.altText ?? '', (n.nodes ?? []).filter((c: Raw) => c.type === 'CAPTION').map(inline).join(''));
      case 'GALLERY': return (n.galleryData?.items ?? []).map((i: Raw) => picture({ src: i.image?.media?.src, width: i.image?.media?.width, height: i.image?.media?.height }, i.altText ?? i.title ?? '', '')).join('');
      case 'VIDEO': {
        const url = String(n.videoData?.video?.src?.url ?? ''), id = url.match(/(?:v=|shorts\/|youtu\.be\/|embed\/)([\w-]{11})/)?.[1];
        if (id) return `<figure class="gvid${url.includes('shorts') ? ' tall' : ''}"><iframe src="https://www.youtube-nocookie.com/embed/${id}" title="${esc(n.videoData?.title || 'Video')}" loading="lazy" allow="encrypted-media; picture-in-picture" allowfullscreen></iframe></figure>`;
        const file = n.videoData?.video?.src?.id;
        return file ? `<figure><video controls preload="none" src="https://video.wixstatic.com/${esc(file)}"></video></figure>` : '';
      }
      case 'BUTTON': { const to = href(n.buttonData?.link); return to ? `<p><a class="btn" href="${to}">${esc(n.buttonData?.text)} <i></i></a></p>` : ''; }
      case 'TABLE': return `<div class="gtable"><table>${(n.nodes ?? []).map((r: Raw, i: number) => `<tr>${(r.nodes ?? []).map((c: Raw) => { const t = i || !n.tableData?.rowHeader ? 'td' : 'th'; return `<${t}>${each(c.nodes)}</${t}>`; }).join('')}</tr>`).join('')}</table></div>`;
      case 'COLLAPSIBLE_LIST': return each(n.nodes);
      case 'COLLAPSIBLE_ITEM': return `<details><summary>${each(n.nodes?.[0]?.nodes)}</summary><div>${each(n.nodes?.[1]?.nodes)}</div></details>`;
      default: return each(n.nodes);
    }
  };
  return each(nodes);
}
