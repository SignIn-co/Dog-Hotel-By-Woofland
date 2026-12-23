/* Dog hotel quote. Rates come from the page (src/build.py), so prices live in one place. */
(function () {
  'use strict';

  /* One rule per dog, never stacked:
     - Lounge and pod: 2nd dog 10% off, 3rd dog 5% off, first dog 5% off from 16 nights or 10% off from 31.
     - Family suite: one price for 1 or 2 dogs, an extra rate for a 3rd, no other discounts. */
  function quote(rates, room, nights, dogs, regular) {
    var r = rates[room], rows = [], total = 0;
    regular = Math.min(regular, dogs);
    function add(label, amount) { rows.push({ label: label, amount: amount }); total += amount; }
    if (r.third) {
      var included = Math.min(dogs, 2), suiteRegular = regular >= included, rate = suiteRegular ? r.regular : r.standard;
      add((included > 1 ? '2 dogs' : '1 dog') + ', $' + rate + ' a night' + (suiteRegular ? ', regular rate' : ''), rate * nights);
      if (dogs > 2) {
        var extra = regular > 2 ? r.thirdRegular : r.third;
        add('3rd dog, $' + extra + ' a night' + (regular > 2 ? ', regular rate' : ''), extra * nights);
      }
      return { rows: rows, total: total };
    }
    for (var i = 1; i <= dogs; i++) {
      var isRegular = i <= regular, base = (isRegular ? r.regular : r.standard) * nights;
      add((dogs > 1 ? 'Dog ' + i : '1 dog') + ', $' + base / nights + ' a night' + (isRegular ? ', regular rate' : ''), base);
      var off = i === 1 ? (nights >= 31 ? 10 : nights >= 16 ? 5 : 0) : i === 2 ? 10 : 5;
      if (off) add((i === 1 ? 'Long stay, first dog' : i === 2 ? 'Second dog' : 'Third dog') + ', ' + off + '% off', -Math.round(base * off / 100));
    }
    return { rows: rows, total: total };
  }
  window.wooflandQuote = quote;

  var form = document.getElementById('quoteForm');
  if (!form) return;
  var rates = JSON.parse(form.dataset.rates), $ = function (id) { return document.getElementById(id); };
  var from = $('qIn'), to = $('qOut'), error = $('qError'), card = $('qCard');
  var DAY = 864e5;
  function iso(d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function utc(v) { var p = v.split('-'); return Date.UTC(p[0], p[1] - 1, p[2]); }
  function plus(v, n) { return new Date(utc(v) + n * DAY).toISOString().slice(0, 10); }
  function nice(v) { return new Date(utc(v)).toLocaleDateString('en-NZ', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC' }); }
  function money(n) { return (n < 0 ? '\u2212$' : '$') + Math.abs(n).toLocaleString('en-NZ'); }
  function picked(name) { return form.elements[name].value; }

  function show() {
    var today = iso(new Date()), a = from.value, b = to.value, dogs = +picked('dogs');
    /* only offer as many regulars as there are dogs */
    Array.prototype.forEach.call(form.elements.regular, function (el) {
      var allowed = +el.value <= dogs;
      el.disabled = !allowed; el.parentNode.hidden = !allowed;
      if (!allowed && el.checked) form.elements.regular[dogs].checked = true;
    });
    $('qRegularLegend').textContent = dogs > 1 ? 'How many are regular daycare dogs?' : 'Is your dog a regular daycare dog?';
    form.querySelector('[data-one]').textContent = dogs > 1 ? '1' : 'Yes';
    form.querySelector('[data-none]').textContent = dogs > 1 ? 'None' : 'No';
    from.min = today; if (a) to.min = plus(a, 1);

    var nights = a && b ? Math.round((utc(b) - utc(a)) / DAY) : 0, message = '';
    if (!a || !b) message = 'Choose a check-in and a check-out date.';
    else if (a < today) message = 'The check-in date has already passed. Please choose today or later.';
    else if (nights < 1) message = 'Check-out needs to be at least one day after check-in.';
    else if (nights > 180) message = 'For stays over 180 nights, please contact us for a price.';
    error.textContent = message;
    [from, to].forEach(function (el) { el.setAttribute('aria-invalid', message ? 'true' : 'false'); });
    card.classList.toggle('off', !!message);
    if (message) { $('qTotal').textContent = '\u2013'; $('qRows').textContent = ''; $('qStay').textContent = 'Check your dates to see the price'; return; }

    var room = picked('room'), result = quote(rates, room, nights, dogs, +picked('regular'));
    $('qRoom').textContent = rates[room].name;
    $('qStay').textContent = nights + (nights > 1 ? ' nights' : ' night') + ', ' + nice(a) + ' to ' + nice(b);
    $('qRows').replaceChildren.apply($('qRows'), result.rows.map(function (row) {
      var li = document.createElement('li'), l = document.createElement('span'), v = document.createElement('b');
      l.textContent = row.label; v.textContent = money(row.amount); li.append(l, v); if (row.amount < 0) li.className = 'less';
      return li;
    }));
    $('qTotal').textContent = money(result.total);
    $('qRegNote').hidden = picked('regular') === '0';
  }

  from.addEventListener('change', function () { if (from.value && (!to.value || to.value <= from.value)) to.value = plus(from.value, 1); });
  form.addEventListener('change', show);
  form.addEventListener('submit', function (e) { e.preventDefault(); show(); });
  var start = new Date(); start.setDate(start.getDate() + 1);
  from.value = iso(start); to.value = plus(from.value, 2);
  show();
})();
