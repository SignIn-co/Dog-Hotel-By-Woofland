// Stops a release that has a file missing. Every script, style, photo and font that a page, style or script points to must be in the build.
// Why: on 29 December 2026 a release without assets/wix.js broke the free trial booking for a day, and nothing noticed.
import { readdirSync, readFileSync, statSync, existsSync } from 'node:fs';
import { join, dirname, posix } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const walk = (dir) => existsSync(dir) ? readdirSync(dir).flatMap((f) => { const p = join(dir, f); return statSync(p).isDirectory() ? walk(p) : [p]; }) : [];
const FILE = /(?<![\w.-])\/(?:assets|img|media)\/[\w./-]+\.(?:js|css|webp|jpe?g|png|svg|gif|mp4|webm|woff2?|ico)\b/g;

export function missing(client) {
  const lost = new Map(), need = (path, from) => { if (!existsSync(join(client, path))) lost.set(path, from); };
  const pages = walk(join(root, 'src')).filter((f) => /\.(html|astro|ts|json)$/.test(f));
  const files = walk(join(client, 'assets')).filter((f) => /\.(js|css)$/.test(f));
  for (const f of [...pages, ...files]) {
    const text = readFileSync(f, 'utf8');
    for (const [path] of text.matchAll(FILE)) need(path, f.slice(root.length + 1));
    if (f.endsWith('.js')) for (const [, path] of text.matchAll(/(?:from|import)\s*\(?\s*["'](\.{1,2}\/[^"'?]+)/g)) need(posix.join('/assets', path), f.slice(root.length + 1));
  }
  return lost;
}
export default function checkRelease() {
  return { name: 'woofland-check-release', hooks: { 'astro:build:done': () => {
    const lost = missing(join(root, 'dist', 'client'));
    if (lost.size) throw new Error('RELEASE STOPPED. These files are used by the website but are not in public/:\n' + [...lost].map(([p, from]) => `  ${p}   (used in ${from})`).join('\n')
      + '\nGet them from GitHub: SignIn-co/Dog-Hotel-By-Woofland, branch woofland-site-preview (img/, assets/, media/), or build with src/build_wix.py there.');
    console.log('[woofland] every file the pages use is in the release');
  } } };
}
