/* Talks to Woofland's Wix account from the visitor's browser: open times, bookings, contact form, analytics.
   The client id is public by design. It only lets a visitor do what any visitor of the website can do. */
import { gap } from './dob.js';
const CLIENT = '4da7e192-c2f5-4c0c-a4c5-487e1fbfe428';
const API = 'https://www.wixapis.com';
const KEY = 'wix-visitor-' + CLIENT;
let memory = null, pending = null;

function load() {
  if (memory) return memory;
  try { memory = JSON.parse(localStorage.getItem(KEY)); } catch { /* storage blocked: a new visitor each time */ }
  return memory;
}
function save(tokens) {
  memory = tokens;
  try { tokens ? localStorage.setItem(KEY, JSON.stringify(tokens)) : localStorage.removeItem(KEY); } catch { /* storage blocked */ }
}
async function mint(body) {
  const res = await fetch(API + '/oauth2/token', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ clientId: CLIENT, ...body }) });
  if (!res.ok) throw new Error('Wix sign-in failed: ' + res.status);
  const t = await res.json();
  return { access: t.access_token, refresh: t.refresh_token, until: Date.now() + t.expires_in * 1000 };
}
async function token() {
  const t = load();
  if (t && t.until - 60000 > Date.now()) return t.access;
  pending ??= (async () => {
    let fresh = null;
    if (t?.refresh) fresh = await mint({ grantType: 'refresh_token', refreshToken: t.refresh }).catch(() => null);
    fresh ??= await mint({ grantType: 'anonymous' });
    save(fresh);
    return fresh.access;
  })().finally(() => { pending = null; });
  return pending;
}

export async function wix(path, body, retry = true) {
  const res = await fetch(API + path, { method: 'POST', headers: { Authorization: await token(), 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) });
  if (res.status === 401 && retry) { save(null); return wix(path, body, false); }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const error = new Error(data?.message || path + ' failed: ' + res.status);
    error.status = res.status;
    error.details = data?.details;
    error.code = data?.details?.applicationError?.code || '';
    throw error;
  }
  return data;
}

/* Wix passes these on to Google Analytics (which feeds Google Ads), Meta, TikTok and OpenAI. */
export function track(name, data) {
  try {
    if (window.wixAnalytics?.trackEvent) window.wixAnalytics.trackEvent(name, data);
    else window.wixDevelopersAnalytics?.triggerEvent?.(name, data);
  } catch (error) { console.warn('Analytics event not sent', error); }
}

/* New Zealand numbers as people type them -> +64... An overseas number keeps its own country code. */
export function phone(value) {
  let d = String(value || '').replace(/[^0-9+]/g, '');
  if (!d) return '';
  if (d.startsWith('00')) d = '+' + d.slice(2);
  if (!d.startsWith('+')) d = d.startsWith('64') && d.length > 9 ? '+' + d : '+64' + d.replace(/^0+/, '');
  return /^\+[1-9]\d{7,14}$/.test(d) ? d : null;
}

const MESSAGES = {
  email: 'Please enter an email address like name@example.com.',
  phone: 'Please enter a phone number we can reach you on.',
  your_dogs_birthday: 'Please choose the day, month and year.',
  your_dogs_weight: 'Please enter a weight between 0.5 and 120 kg.',
};
const hint = (name) => MESSAGES[name.replace(/^dog\d_/, '')];
function problem(input, form) {
  if (input.type === 'hidden') return input.value ? '' : hint(input.name);          // a birthday, made of three lists
  if (input.type === 'radio') return input.required && !form.elements[input.name].value ? 'Please choose one.' : '';
  if (input.required && !input.value.trim()) return input.validity.badInput ? hint(input.name) || 'Please check this.' : 'Please fill this in.';
  if (!input.checkValidity()) return hint(input.name) || 'Please check this.';
  if (input.type === 'tel' && input.value.trim() && !phone(input.value)) return MESSAGES.phone;
  return '';
}
function show(input, text) {
  const box = document.getElementById('f-' + input.name + '-err');
  if (box) box.textContent = text;
  if (input.type === 'radio') document.getElementById('f-' + input.name)?.toggleAttribute('data-bad', !!text);
  else for (const el of input.type === 'hidden' ? input.closest('[data-dob]').querySelectorAll('select') : [input]) {
    if (text && !(input.type === 'hidden' && el.value)) el.setAttribute('aria-invalid', 'true');
    else el.removeAttribute('aria-invalid');
  }
}
/* Errors appear when a box is left or the form is sent, and clear as soon as they are fixed. */
export function validation(form) {
  const seen = () => [...form.querySelectorAll('input[name],textarea[name]')].filter((el) => !el.closest('[hidden]') && document.getElementById('f-' + el.name + '-err'));
  form.addEventListener('focusout', (e) => { const el = e.target; if (el.name && el.type !== 'radio' && el.value.trim() && seen().includes(el)) show(el, problem(el, form)); });
  const clear = (e) => { const el = e.target; if (el.name && seen().includes(el) && !problem(el, form)) show(el, ''); };
  form.addEventListener('input', clear);
  form.addEventListener('change', clear);
  return () => {
    let first = null;
    const done = new Set();
    for (const el of seen()) {
      if (done.has(el.name)) continue;
      done.add(el.name);
      const text = problem(el, form);
      show(el, text);
      if (text && !first) first = el;
    }
    if (first?.type === 'hidden') first = gap(first);
    first?.focus();
    first?.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    return !first;
  };
}
