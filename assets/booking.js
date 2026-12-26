/* Free assessment booking, straight into the Wix calendar. Times come from Wix, so what is shown here is what is open. */
import { wix, track, phone, validation } from './wix.js?v=9223b114d638';
const SERVICE = 'e11204b4-4437-475e-beb8-d6bfe69ee846', NAME = 'Dog Assessment & Trial Session';
const BOOKINGS_APP = '13d21c63-b5ec-5912-8397-c3a5ddb27a97', STAFF = '1cd44cf8-756f-41c3-bd90-3e2ffcaf1155';
const ZONE = 'Pacific/Auckland', WINDOW = 90, FIRST = 8;
const $ = (id) => document.getElementById(id);
const form = $('bookForm'), days = $('bDays'), times = $('bTimes'), more = $('bMore'), status = $('bStatus'), button = form.querySelector('button[type=submit]');
const valid = validation(form);
let slots = [], chosen = null, held = null;

/* Slot times are Auckland wall-clock text ("2027-01-05T10:30:00"), so read them as text, never in the visitor's own zone. */
const asDate = (local) => new Date(local.slice(0, 10) + 'T12:00:00Z');
const day = (local, options) => new Intl.DateTimeFormat('en-NZ', { timeZone: 'UTC', ...options }).format(asDate(local));
const clock = (local) => { const [h, m] = local.slice(11, 16).split(':').map(Number); return (h % 12 || 12) + ':' + String(m).padStart(2, '0') + (h < 12 ? ' am' : ' pm'); };
const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: ZONE, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
const later = (date, n) => { const d = new Date(date + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };

$('f-your_dogs_birthday').max = today();

/* More than one dog: "Yes" opens a form for the second dog, and a third can be added. They all come on the same booking, in the same slot.
   In Wix the first dog fills the usual boxes; the others are written out in the form's "Second dog" and "Third dog" boxes. */
const MANY = 'do_you_need_an_assessment_for_more_than_one_dog_if_yes_please_su', EXTRA = [['second', 'second_dog_4c1e'], ['third', 'third_dog_9b27']];
const others = $('moreDogs'), addRow = $('addDogRow'), addButton = $('addDog');
const otherDogs = () => (others.hidden ? [] : [...others.children].map((_, i) => {
  const get = (k) => form.elements[`dog${i + 2}_${k}`].value.trim();
  const born = get('your_dogs_birthday');
  return { name: get('name'), box: EXTRA[i][1], text: `${get('name')}, ${get('breed')}. ${get('gender')}. Born ${born && new Intl.DateTimeFormat('en-NZ', { timeZone: 'UTC', dateStyle: 'medium' }).format(asDate(born))}. ${get('your_dogs_weight')} kg. Fully vaccinated: ${get('vaccinated')}. Allergies or health conditions: ${get('health').replace(/\s+/g, ' ') || 'none given'}.` };
}));
function showDogs() {
  const n = others.children.length, yes = form.elements[MANY].value === 'Yes';
  others.hidden = addRow.hidden = !yes;
  addButton.hidden = n >= EXTRA.length;
  $('dogLimit').hidden = n < EXTRA.length;
  $('bDogsRow').hidden = !yes;
  $('bDogs').textContent = n + 1;
}
function addDog() {
  const n = others.children.length;
  others.insertAdjacentHTML('beforeend', $('dogTpl').innerHTML.replaceAll('dogN', 'dog' + (n + 2)).replace('WORD', EXTRA[n][0]));
  $(`f-dog${n + 2}_your_dogs_birthday`).max = today();
}
form.addEventListener('change', (event) => {
  if (event.target.name !== MANY) return;
  if (event.target.value === 'Yes' && !others.children.length) addDog();
  showDogs();
});
addButton.addEventListener('click', () => { addDog(); showDogs(); others.lastElementChild.querySelector('input').focus(); });
others.addEventListener('click', (event) => {
  if (!event.target.closest('.rmdog')) return;
  others.lastElementChild.remove();                          // only the last dog has the button, so the numbers always stay in order
  if (!others.children.length) form.querySelector(`[name="${MANY}"][value="No"]`).checked = true;
  showDogs();
  (others.children.length ? addButton : form.querySelector(`[name="${MANY}"][value="No"]`)).focus();
});

async function open() {
  const list = [];
  let cursor;
  do {
    const page = await wix('/service-availability/v2/time-slots', {
      serviceId: SERVICE, fromLocalDate: today() + 'T00:00:00', toLocalDate: later(today(), WINDOW) + 'T00:00:00', timeZone: ZONE, bookable: true,
      cursorPaging: { limit: 1000, ...(cursor ? { cursor } : {}) }, includeResourceTypeIds: [STAFF],
    });
    list.push(...(page.timeSlots || []));
    cursor = page.cursorPagingMetadata?.cursors?.next;
  } while (cursor);
  const seen = new Set();
  return list.filter((s) => s.bookable && !seen.has(s.localStartDate) && seen.add(s.localStartDate)).sort((a, b) => a.localStartDate.localeCompare(b.localStartDate));
}
function pill(name, value, className, content) {
  const label = document.createElement('label'), input = document.createElement('input'), span = document.createElement('span');
  label.className = className;
  Object.assign(input, { type: 'radio', name, value, required: true });
  span.append(...content);
  label.append(input, span);
  return label;
}
const el = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });
function message(text) { days.replaceChildren(Object.assign(el('p', text), { className: 'bload' })); }

function drawDays(all) {
  const byDay = Map.groupBy ? Map.groupBy(slots, (s) => s.localStartDate.slice(0, 10)) : slots.reduce((m, s) => { const k = s.localStartDate.slice(0, 10); m.set(k, [...(m.get(k) || []), s]); return m; }, new Map());
  const keys = [...byDay.keys()], shown = all ? keys : keys.slice(0, FIRST);
  const picked = form.elements.day?.value;
  days.replaceChildren(...shown.map((k) => pill('day', k, 'bday', [el('small', day(k, { weekday: 'long' })), el('b', day(k, { day: 'numeric', month: 'short' })), el('small', byDay.get(k).length === 1 ? '1 slot left' : byDay.get(k).length + ' slots')])));
  const again = picked && days.querySelector(`input[value="${picked}"]`);
  if (again) again.checked = true;
  more.hidden = shown.length === keys.length;
}
function pickDay(key) {
  chosen = null;
  times.replaceChildren(...slots.filter((s) => s.localStartDate.startsWith(key)).map((s) => pill('time', s.localStartDate, '', [clock(s.localStartDate)])));
  $('f-time').hidden = false;
  $('bDate').textContent = day(key, { weekday: 'short', day: 'numeric', month: 'short' });
  $('bTime').textContent = 'Now choose a time';
}
form.addEventListener('change', (event) => {
  if (event.target.name === 'day') pickDay(event.target.value);
  if (event.target.name === 'time') { chosen = slots.find((s) => s.localStartDate === event.target.value); $('bTime').textContent = clock(chosen.localStartDate); }
  status.textContent = '';
});
more.addEventListener('click', () => { const n = days.querySelectorAll('input').length; drawDays(true); days.querySelectorAll('input')[n]?.focus(); });

async function refresh() {
  try {
    slots = await open();
    if (slots.length) drawDays(false);
    else message('There are no online times open right now. Please call 0800 147 369 and we’ll find one for you.');
  } catch (error) {
    console.error(error);
    message('We couldn’t load the available times. Please refresh the page, or call 0800 147 369 to book.');
  }
}

function answers() {
  const out = {};
  for (const [name, value] of new FormData(form)) {
    if (name === 'day' || name === 'time' || /^dog\d_/.test(name) || !value.trim()) continue;
    out[name] = name === 'phone' ? phone(value) : name === 'your_dogs_weight' ? Number(value) : value.trim();
  }
  for (const dog of otherDogs()) out[dog.box] = dog.text;
  return out;
}
/* Three steps on Wix's side: create the booking, hold it in a cart, place the free order. If a later step fails, trying again
   carries on from there, so nobody ends up with two bookings. */
async function book() {
  const formSubmission = answers(), key = JSON.stringify([chosen.localStartDate, formSubmission]);
  if (held?.key !== key) held = { key };
  if (!held.booking) {
    const place = chosen.location;
    const created = await wix('/bookings/v2/bookings', {
      booking: { selectedPaymentOption: 'OFFLINE', totalParticipants: 1, bookedEntity: { slot: {
        serviceId: SERVICE, scheduleId: chosen.scheduleId, startDate: chosen.localStartDate, endDate: chosen.localEndDate, timezone: ZONE,
        resourceSelections: [{ resourceTypeId: STAFF, selectionMethod: 'ANY_RESOURCE' }],
        location: { ...(place?.id ? { id: place.id } : {}), ...(place?.name ? { name: place.name } : {}), locationType: 'OWNER_BUSINESS' },
      } } },
      participantNotification: { notifyParticipants: true, metadata: { channels: 'EMAIL,SMS' } }, sendSmsReminder: true, formSubmission,
    });
    held.booking = created.booking.id;
    held.contact = created.booking.contactDetails;
  }
  if (!held.cart) {
    const c = held.contact || {}, customerInfo = {};
    for (const k of ['firstName', 'lastName', 'phone', 'email']) if (c[k]) customerInfo[k] = c[k];
    const cart = await wix('/ecom/v2/carts', {
      catalogItems: [{ quantity: 1, catalogReference: { catalogItemId: held.booking, appId: BOOKINGS_APP } }],
      cart: { source: { channelType: 'WEB' }, ...(chosen.location?.id ? { businessInfo: { locationId: chosen.location.id } } : {}), ...(Object.keys(customerInfo).length ? { customerInfo } : {}) },
    });
    held.cart = cart.id || cart.cart.id;
  }
  await wix(`/ecom/v2/carts/${held.cart}/calculate`);
  const order = await wix(`/ecom/v2/carts/${held.cart}/place-order`);
  return { bookingId: held.booking, orderId: order.orderId || order.order?.id };
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  status.textContent = '';
  if (!valid()) return;
  if (!chosen) { status.textContent = 'Please choose a day and a time first.'; days.querySelector('input')?.focus(); return; }
  const label = button.firstChild;
  button.disabled = true;
  label.textContent = 'Booking… ';
  try {
    const result = await book();
    // Reported the way Wix's own booking page does it: an order for a SERVICE. Wix turns that into GA4's "schedule" event, which is what
    // Google Ads counts, and into "Schedule" for Meta and TikTok. A plain Schedule event never reaches Google.
    track('Purchase', { origin: 'Bookings', id: result.orderId, orderId: result.orderId, bookingId: result.bookingId, revenue: 0, currency: 'NZD',
      contents: [{ id: SERVICE, name: NAME, category: 'Assessment & Trial', price: 0, currency: 'NZD', quantity: 1, productType: 'SERVICE' }] });
    const names = [form.elements.short_answe_your_dogs_name.value.trim(), ...otherDogs().map((d) => d.name)];
    const dogs = names.length > 1 ? names.slice(0, -1).join(', ') + ' and ' + names.at(-1) : names[0];
    $('bDoneText').textContent = `We’ll see ${dogs} on ${day(chosen.localStartDate, { weekday: 'long', day: 'numeric', month: 'long' })} at ${clock(chosen.localStartDate)}, at 137 Wairau Road, Wairau Valley. A confirmation is on its way to ${form.elements.email.value.trim()}.`;
    form.hidden = true;
    $('bDone').hidden = false;
    $('bDoneTitle').focus();
    $('book').scrollIntoView({ block: 'start' });
  } catch (error) {
    console.error(error);
    if (['SLOT_NOT_AVAILABLE', 'SESSION_CAPACITY_EXCEEDED', 'SCHEDULE_CAPACITY_EXCEEDED', 'BOOKING_POLICY_VIOLATION'].includes(error.code)) {
      status.textContent = 'Sorry, that time has just been taken. Please choose another one.';
      held = chosen = null;
      $('f-time').hidden = true;
      $('bDate').textContent = 'Pick a day';
      $('bTime').textContent = 'and a time that suits you';
      await refresh();
      days.querySelector('input')?.focus();
    } else status.textContent = 'Your booking didn’t go through. Please try again, or call 0800 147 369 and we’ll book it for you.';
  }
  button.disabled = false;
  label.textContent = 'Confirm booking ';
});
refresh();
