// The Google rating is stored once a week by the scheduled task. The pages already show the last known figures, so any problem here is silent.
import type { APIRoute } from 'astro';
export const GET: APIRoute = async () => {
  const none = new Response(null, { status: 204 });
  try {
    const res = await fetch('https://site.woofland.app/google-rating.json', { signal: AbortSignal.timeout(4000) });
    if (!res.ok) return none;
    const { rating, count, checked } = await res.json();
    if (!(rating >= 1 && rating <= 5) || !(count > 0)) return none;
    return new Response(JSON.stringify({ rating, count, checked }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=3600' } });
  } catch {
    return none;
  }
};
