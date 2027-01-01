/* Book a daycare day with a voucher. Open days and bookings come from the Woofland ops app, which knows the clients and the daily limit.
   The offer's own name is in the form's data-offer, so the same page works for the next promotion. */
import { phone, validation } from './wix.js';
const $ = (id) => document.getElementById(id);
const form = $('voucherForm'), days = $('vDays'), status = $('vStatus'), more = $('vMoreDogs'), add = $('vAddDog'), button = form.querySelector('button[type=submit]');
const API = `https://ops.woofland.app/vouchers/${form.dataset.offer}/`;
const OFF = Number(form.dataset.off), MOST = 4;
const CALL = 'call 0800 147 369';
const valid = validation(form);
const say = (iso, options) => new Intl.DateTimeFormat('en-NZ', { timeZone: 'UTC', ...options }).format(new Date(iso + 'T12:00:00Z')).replace(',', '');
const long = (iso) => say(iso, { weekday: 'long', day: 'numeric', month: 'long' });
const el = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });
const and = (list) => (list.length > 1 ? list.slice(0, -1).join(', ') + ' and ' + list[list.length - 1] : list[0]);

function message(text) { days.replaceChildren(Object.assign(el('p', text), { className: 'bload' })); }
function draw(list) {
  const picked = form.elements.day?.value;
  days.replaceChildren(...list.map(({ date, open }) => {
    const label = document.createElement('label'), input = document.createElement('input'), span = document.createElement('span');
    label.className = 'bday';
    Object.assign(input, { type: 'radio', name: 'day', value: date, required: true, disabled: !open, checked: open && date === picked });
    span.append(el('small', say(date, { weekday: 'long' })), el('b', say(date, { day: 'numeric', month: 'short' })), el('small', open ? 'Available' : 'Full'));
    label.append(input, span);
    return label;
  }));
  if (picked && !form.elements.day?.value) $('vDate').textContent = 'Pick a day';
  rest.hidden = list.length <= 10;
}
/* On a phone the later days wait behind a button (see .vshort in the styles). */
const rest = $('vRest');
rest.addEventListener('click', () => { days.classList.remove('vshort'); rest.remove(); days.querySelectorAll('input')[10]?.focus(); });
async function refresh() {
  try {
    const res = await fetch(API + 'days/');
    if (!res.ok) throw new Error('Days failed: ' + res.status);
    const offer = await res.json();
    if (offer.open) return draw(offer.days);
    message(offer.days.length ? `Every voucher day is full now. Please ${CALL} and we’ll see what we can do.` : 'This offer has finished. Thank you to everyone who used it.');
    button.disabled = true;
  } catch (error) {
    console.error(error);
    message(`We couldn’t load the days. Please refresh the page, or ${CALL} and we’ll book it for you.`);
  }
}

/* Every dog gets its own voucher. */
const dogs = () => [...form.querySelectorAll('input[data-dog]')];
function count() {
  const n = dogs().length;
  $('vDogs').textContent = n;
  $('vOff').textContent = '$' + OFF * n;
  add.hidden = n >= MOST;
}
add.addEventListener('click', () => {
  const n = dogs().length + 1, box = document.createElement('div');
  box.innerHTML = $('vDogTpl').innerHTML.replaceAll('dogN', 'dog' + n);
  const field = box.firstElementChild;
  more.append(field);
  count();
  field.querySelector('input').focus();
});
more.addEventListener('click', (event) => {
  if (!event.target.closest('.rmdog')) return;
  more.lastElementChild.remove();                            // only the last dog has the button, so the numbers stay in order
  count();
  add.focus();
});
form.addEventListener('change', (event) => {
  if (event.target.name === 'day') $('vDate').textContent = say(event.target.value, { weekday: 'short', day: 'numeric', month: 'short' });
  status.textContent = '';
});

function done(results) {
  const at = (state) => results.filter((d) => d.state === state), names = (list) => and(list.map((d) => d.dog));
  const booked = at('booked'), checking = at('checking'), used = at('used'), lines = [];
  if (booked.length) lines.push(`${names(booked)} ${booked.length > 1 ? 'are' : 'is'} coming to daycare on ${long(booked[0].day)}, with $${OFF} off${booked.length > 1 ? ' each' : ''}. Your confirmation and invoice will come by email.`);
  if (checking.length) lines.push(`We’re checking the details for ${names(checking)}. Our team will contact you soon to confirm ${long(checking[0].day)}.`);
  for (const dog of used) lines.push(`${dog.dog} has already used this voucher, for ${long(dog.day)}. To change the day, please ${CALL}.`);
  $('vDoneTitle').innerHTML = booked.length ? 'You’re <span class="it">booked in.</span>' : checking.length ? 'We’ve got <span class="it">your request.</span>' : 'Already <span class="it">booked.</span>';
  $('vDoneText').replaceChildren(...lines.map((line) => el('p', line)));
  form.hidden = true;
  $('vDone').hidden = false;
  $('vDoneTitle').focus();
  $('voucher').scrollIntoView({ block: 'start' });
}
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  status.textContent = '';
  if (!valid()) return;
  const value = (name) => form.elements[name].value.trim();
  if (!form.elements.day?.value) { status.textContent = 'Please choose a day first.'; days.querySelector('input:enabled')?.focus(); return; }
  button.disabled = true;
  button.firstChild.textContent = 'Booking… ';
  try {
    const res = await fetch(API + 'book/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({
      day: form.elements.day.value, name: value('your_name'), email: value('email'), phone: phone(value('phone')), dogs: dogs().map((d) => d.value.trim()), website: value('website') }) });
    const answer = await res.json();
    if (answer.ok && answer.dogs.length) return done(answer.dogs);
    status.textContent = answer.error || `That didn’t go through. Please try again, or ${CALL}.`;
    if (!answer.ok) await refresh();
  } catch (error) {
    console.error(error);
    status.textContent = `That didn’t go through. Please try again, or ${CALL} and we’ll book it for you.`;
  } finally {
    button.disabled = false;
    button.firstChild.textContent = 'Book this day ';
  }
});
count();
refresh();
