/* A birthday as three lists: day, month, year. They only ever offer real dates from the last 25 years up to today (Auckland time),
   so a wrong year or a future date can't be chosen. The date itself is kept in a hidden box as 2020-03-05. */
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'June', 'July', 'Aug', 'Sept', 'Oct', 'Nov', 'Dec'];
const now = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Pacific/Auckland', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()).split('-').map(Number);
const two = (n) => String(n).padStart(2, '0');

function fill(select, options) {
  const kept = select.value;
  select.length = 1;                                   // the first option is the word Day, Month or Year
  for (const [value, text] of options) select.add(new Option(text, value));
  select.value = options.some(([value]) => String(value) === kept) ? kept : '';
}
export function birthdays(root) {
  for (const box of root.querySelectorAll('[data-dob]')) {
    if (box.dataset.ready) continue;
    box.dataset.ready = 'yes';
    const [day, month, year] = box.querySelectorAll('select'), date = box.querySelector('input[type=hidden]');
    const [thisYear, thisMonth, thisDay] = now();
    const update = () => {
      const y = Number(year.value), recent = y === thisYear;
      fill(month, MONTHS.slice(0, recent ? thisMonth : 12).map((name, i) => [i + 1, name]));
      const m = Number(month.value);
      const last = recent && m === thisMonth ? thisDay : m ? new Date(Date.UTC(y || 2024, m, 0)).getUTCDate() : 31;
      fill(day, Array.from({ length: last }, (_, i) => [i + 1, i + 1]));
      const value = y && m && day.value ? `${y}-${two(m)}-${two(day.value)}` : '';
      if (value === date.value) return;
      date.value = value;
      date.dispatchEvent(new Event('change', { bubbles: true }));
    };
    fill(year, Array.from({ length: 26 }, (_, i) => [thisYear - i, thisYear - i]));
    box.addEventListener('change', (event) => { if (event.target !== date) update(); });
    update();
  }
}
/* Where to put the cursor when the birthday is missing: the first list that is still empty. */
export const gap = (date) => [...date.closest('[data-dob]').querySelectorAll('select')].find((s) => !s.value) || date.closest('[data-dob]').querySelector('select');
