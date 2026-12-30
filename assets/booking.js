// src/forms/dob.js
var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "June", "July", "Aug", "Sept", "Oct", "Nov", "Dec"];
var now = () => new Intl.DateTimeFormat("en-CA", { timeZone: "Pacific/Auckland", year: "numeric", month: "2-digit", day: "2-digit" }).format(/* @__PURE__ */ new Date()).split("-").map(Number);
var two = (n) => String(n).padStart(2, "0");
function fill(select, options) {
  const kept = select.value;
  select.length = 1;
  for (const [value, text] of options) select.add(new Option(text, value));
  select.value = options.some(([value]) => String(value) === kept) ? kept : "";
}
function birthdays(root) {
  for (const box of root.querySelectorAll("[data-dob]")) {
    if (box.dataset.ready) continue;
    box.dataset.ready = "yes";
    const [day2, month, year] = box.querySelectorAll("select"), date = box.querySelector("input[type=hidden]");
    const [thisYear, thisMonth, thisDay] = now();
    const update = () => {
      const y = Number(year.value), recent = y === thisYear;
      fill(month, MONTHS.slice(0, recent ? thisMonth : 12).map((name, i) => [i + 1, name]));
      const m = Number(month.value);
      const last = recent && m === thisMonth ? thisDay : m ? new Date(Date.UTC(y || 2024, m, 0)).getUTCDate() : 31;
      fill(day2, Array.from({ length: last }, (_, i) => [i + 1, i + 1]));
      const value = y && m && day2.value ? `${y}-${two(m)}-${two(day2.value)}` : "";
      if (value === date.value) return;
      date.value = value;
      date.dispatchEvent(new Event("change", { bubbles: true }));
    };
    fill(year, Array.from({ length: 26 }, (_, i) => [thisYear - i, thisYear - i]));
    box.addEventListener("change", (event) => {
      if (event.target !== date) update();
    });
    update();
  }
}
var gap = (date) => [...date.closest("[data-dob]").querySelectorAll("select")].find((s) => !s.value) || date.closest("[data-dob]").querySelector("select");

// src/forms/wix.js
var CLIENT = "4da7e192-c2f5-4c0c-a4c5-487e1fbfe428";
var API = "https://www.wixapis.com";
var KEY = "wix-visitor-" + CLIENT;
var memory = null;
var pending = null;
function load() {
  if (memory) return memory;
  try {
    memory = JSON.parse(localStorage.getItem(KEY));
  } catch {
  }
  return memory;
}
function save(tokens) {
  memory = tokens;
  try {
    tokens ? localStorage.setItem(KEY, JSON.stringify(tokens)) : localStorage.removeItem(KEY);
  } catch {
  }
}
async function mint(body) {
  const res = await fetch(API + "/oauth2/token", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ clientId: CLIENT, ...body }) });
  if (!res.ok) throw new Error("Wix sign-in failed: " + res.status);
  const t = await res.json();
  return { access: t.access_token, refresh: t.refresh_token, until: Date.now() + t.expires_in * 1e3 };
}
async function token() {
  const t = load();
  if (t && t.until - 6e4 > Date.now()) return t.access;
  pending ?? (pending = (async () => {
    let fresh = null;
    if (t?.refresh) fresh = await mint({ grantType: "refresh_token", refreshToken: t.refresh }).catch(() => null);
    fresh ?? (fresh = await mint({ grantType: "anonymous" }));
    save(fresh);
    return fresh.access;
  })().finally(() => {
    pending = null;
  }));
  return pending;
}
async function wix(path, body, retry = true) {
  const res = await fetch(API + path, { method: "POST", headers: { Authorization: await token(), "Content-Type": "application/json" }, body: JSON.stringify(body ?? {}) });
  if (res.status === 401 && retry) {
    save(null);
    return wix(path, body, false);
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const error = new Error(data?.message || path + " failed: " + res.status);
    error.status = res.status;
    error.details = data?.details;
    error.code = data?.details?.applicationError?.code || "";
    throw error;
  }
  return data;
}
function track(name, data) {
  try {
    if (window.wixAnalytics?.trackEvent) window.wixAnalytics.trackEvent(name, data);
    else window.wixDevelopersAnalytics?.triggerEvent?.(name, data);
  } catch (error) {
    console.warn("Analytics event not sent", error);
  }
}
function phone(value) {
  let d = String(value || "").replace(/[^0-9+]/g, "");
  if (!d) return "";
  if (d.startsWith("00")) d = "+" + d.slice(2);
  if (!d.startsWith("+")) d = d.startsWith("64") && d.length > 9 ? "+" + d : "+64" + d.replace(/^0+/, "");
  return /^\+[1-9]\d{7,14}$/.test(d) ? d : null;
}
var MESSAGES = {
  email: "Please enter an email address like name@example.com.",
  phone: "Please enter a phone number we can reach you on.",
  your_dogs_birthday: "Please choose the day, month and year.",
  your_dogs_weight: "Please enter a weight between 0.5 and 120 kg."
};
var hint = (name) => MESSAGES[name.replace(/^dog\d_/, "")];
function problem(input, form2) {
  if (input.type === "hidden") return input.value ? "" : hint(input.name);
  if (input.type === "radio") return input.required && !form2.elements[input.name].value ? "Please choose one." : "";
  if (input.required && !input.value.trim()) return input.validity.badInput ? hint(input.name) || "Please check this." : "Please fill this in.";
  if (!input.checkValidity()) return hint(input.name) || "Please check this.";
  if (input.type === "tel" && input.value.trim() && !phone(input.value)) return MESSAGES.phone;
  return "";
}
function show(input, text) {
  const box = document.getElementById("f-" + input.name + "-err");
  if (box) box.textContent = text;
  if (input.type === "radio") document.getElementById("f-" + input.name)?.toggleAttribute("data-bad", !!text);
  else for (const el2 of input.type === "hidden" ? input.closest("[data-dob]").querySelectorAll("select") : [input]) {
    if (text && !(input.type === "hidden" && el2.value)) el2.setAttribute("aria-invalid", "true");
    else el2.removeAttribute("aria-invalid");
  }
}
function validation(form2) {
  const seen = () => [...form2.querySelectorAll("input[name],textarea[name]")].filter((el2) => !el2.closest("[hidden]") && document.getElementById("f-" + el2.name + "-err"));
  form2.addEventListener("focusout", (e) => {
    const el2 = e.target;
    if (el2.name && el2.type !== "radio" && el2.value.trim() && seen().includes(el2)) show(el2, problem(el2, form2));
  });
  const clear = (e) => {
    const el2 = e.target;
    if (el2.name && seen().includes(el2) && !problem(el2, form2)) show(el2, "");
  };
  form2.addEventListener("input", clear);
  form2.addEventListener("change", clear);
  return () => {
    let first = null;
    const done = /* @__PURE__ */ new Set();
    for (const el2 of seen()) {
      if (done.has(el2.name)) continue;
      done.add(el2.name);
      const text = problem(el2, form2);
      show(el2, text);
      if (text && !first) first = el2;
    }
    if (first?.type === "hidden") first = gap(first);
    first?.focus();
    first?.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    return !first;
  };
}

// src/forms/booking.js
var SERVICE = "e11204b4-4437-475e-beb8-d6bfe69ee846";
var NAME = "Dog Assessment & Trial Session";
var BOOKINGS_APP = "13d21c63-b5ec-5912-8397-c3a5ddb27a97";
var STAFF = "1cd44cf8-756f-41c3-bd90-3e2ffcaf1155";
var ZONE = "Pacific/Auckland";
var WINDOW = 90;
var FIRST = 8;
var $ = (id) => document.getElementById(id);
var form = $("bookForm");
var days = $("bDays");
var times = $("bTimes");
var more = $("bMore");
var status = $("bStatus");
var button = form.querySelector("button[type=submit]");
var valid = validation(form);
var slots = [];
var chosen = null;
var held = null;
var asDate = (local) => /* @__PURE__ */ new Date(local.slice(0, 10) + "T12:00:00Z");
var day = (local, options) => new Intl.DateTimeFormat("en-NZ", { timeZone: "UTC", ...options }).format(asDate(local));
var clock = (local) => {
  const [h, m] = local.slice(11, 16).split(":").map(Number);
  return (h % 12 || 12) + ":" + String(m).padStart(2, "0") + (h < 12 ? " am" : " pm");
};
var today = () => new Intl.DateTimeFormat("en-CA", { timeZone: ZONE, year: "numeric", month: "2-digit", day: "2-digit" }).format(/* @__PURE__ */ new Date());
var later = (date, n) => {
  const d = /* @__PURE__ */ new Date(date + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
};
birthdays(form);
var MANY = "do_you_need_an_assessment_for_more_than_one_dog_if_yes_please_su";
var EXTRA = [["second", "second_dog_4c1e"], ["third", "third_dog_9b27"]];
var others = $("moreDogs");
var addRow = $("addDogRow");
var addButton = $("addDog");
var otherDogs = () => others.hidden ? [] : [...others.children].map((_, i) => {
  const get = (k) => form.elements[`dog${i + 2}_${k}`].value.trim();
  const born = get("your_dogs_birthday");
  return { name: get("name"), box: EXTRA[i][1], text: `${get("name")}, ${get("breed")}. ${get("gender")}. Born ${born && new Intl.DateTimeFormat("en-NZ", { timeZone: "UTC", dateStyle: "medium" }).format(asDate(born))}. ${get("your_dogs_weight")} kg. Fully vaccinated: ${get("vaccinated")}. Allergies or health conditions: ${get("health").replace(/\s+/g, " ") || "none given"}.` };
});
function showDogs() {
  const n = others.children.length, yes = form.elements[MANY].value === "Yes";
  others.hidden = addRow.hidden = !yes;
  addButton.hidden = n >= EXTRA.length;
  $("dogLimit").hidden = n < EXTRA.length;
  $("bDogsRow").hidden = !yes;
  $("bDogs").textContent = n + 1;
}
function addDog() {
  const n = others.children.length;
  others.insertAdjacentHTML("beforeend", $("dogTpl").innerHTML.replaceAll("dogN", "dog" + (n + 2)).replace("WORD", EXTRA[n][0]));
  birthdays(others);
}
form.addEventListener("change", (event) => {
  if (event.target.name !== MANY) return;
  if (event.target.value === "Yes" && !others.children.length) addDog();
  showDogs();
});
addButton.addEventListener("click", () => {
  addDog();
  showDogs();
  others.lastElementChild.querySelector("input").focus();
});
others.addEventListener("click", (event) => {
  if (!event.target.closest(".rmdog")) return;
  others.lastElementChild.remove();
  if (!others.children.length) form.querySelector(`[name="${MANY}"][value="No"]`).checked = true;
  showDogs();
  (others.children.length ? addButton : form.querySelector(`[name="${MANY}"][value="No"]`)).focus();
});
async function open() {
  const list = [];
  let cursor;
  do {
    const page = await wix("/service-availability/v2/time-slots", {
      serviceId: SERVICE,
      fromLocalDate: today() + "T00:00:00",
      toLocalDate: later(today(), WINDOW) + "T00:00:00",
      timeZone: ZONE,
      bookable: true,
      cursorPaging: { limit: 1e3, ...cursor ? { cursor } : {} },
      includeResourceTypeIds: [STAFF]
    });
    list.push(...page.timeSlots || []);
    cursor = page.cursorPagingMetadata?.cursors?.next;
  } while (cursor);
  const seen = /* @__PURE__ */ new Set();
  return list.filter((s) => s.bookable && !seen.has(s.localStartDate) && seen.add(s.localStartDate)).sort((a, b) => a.localStartDate.localeCompare(b.localStartDate));
}
function pill(name, value, className, content) {
  const label = document.createElement("label"), input = document.createElement("input"), span = document.createElement("span");
  label.className = className;
  Object.assign(input, { type: "radio", name, value, required: true });
  span.append(...content);
  label.append(input, span);
  return label;
}
var el = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });
function message(text) {
  days.replaceChildren(Object.assign(el("p", text), { className: "bload" }));
}
function drawDays(all) {
  const byDay = Map.groupBy ? Map.groupBy(slots, (s) => s.localStartDate.slice(0, 10)) : slots.reduce((m, s) => {
    const k = s.localStartDate.slice(0, 10);
    m.set(k, [...m.get(k) || [], s]);
    return m;
  }, /* @__PURE__ */ new Map());
  const keys = [...byDay.keys()], shown = all ? keys : keys.slice(0, FIRST);
  const picked = form.elements.day?.value;
  days.replaceChildren(...shown.map((k) => pill("day", k, "bday", [el("small", day(k, { weekday: "long" })), el("b", day(k, { day: "numeric", month: "short" })), el("small", byDay.get(k).length === 1 ? "1 slot left" : byDay.get(k).length + " slots")])));
  const again = picked && days.querySelector(`input[value="${picked}"]`);
  if (again) again.checked = true;
  more.hidden = shown.length === keys.length;
}
function pickDay(key) {
  chosen = null;
  times.replaceChildren(...slots.filter((s) => s.localStartDate.startsWith(key)).map((s) => pill("time", s.localStartDate, "", [clock(s.localStartDate)])));
  $("f-time").hidden = false;
  $("bDate").textContent = day(key, { weekday: "short", day: "numeric", month: "short" });
  $("bTime").textContent = "Now choose a time";
}
form.addEventListener("change", (event) => {
  if (event.target.name === "day") pickDay(event.target.value);
  if (event.target.name === "time") {
    chosen = slots.find((s) => s.localStartDate === event.target.value);
    $("bTime").textContent = clock(chosen.localStartDate);
  }
  status.textContent = "";
});
more.addEventListener("click", () => {
  const n = days.querySelectorAll("input").length;
  drawDays(true);
  days.querySelectorAll("input")[n]?.focus();
});
async function refresh() {
  try {
    slots = await open();
    if (slots.length) drawDays(false);
    else message("There are no online times open right now. Please call 0800 147 369 and we’ll find one for you.");
  } catch (error) {
    console.error(error);
    message("We couldn’t load the available times. Please refresh the page, or call 0800 147 369 to book.");
  }
}
function answers() {
  const out = {};
  for (const [name, value] of new FormData(form)) {
    if (name === "day" || name === "time" || /^dog\d_/.test(name) || !value.trim()) continue;
    out[name] = name === "phone" ? phone(value) : name === "your_dogs_weight" ? Number(value) : value.trim();
  }
  for (const dog of otherDogs()) out[dog.box] = dog.text;
  return out;
}
async function book() {
  const formSubmission = answers(), key = JSON.stringify([chosen.localStartDate, formSubmission]);
  if (held?.key !== key) held = { key };
  if (!held.booking) {
    const place = chosen.location;
    const created = await wix("/bookings/v2/bookings", {
      booking: { selectedPaymentOption: "OFFLINE", totalParticipants: 1, bookedEntity: { slot: {
        serviceId: SERVICE,
        scheduleId: chosen.scheduleId,
        startDate: chosen.localStartDate,
        endDate: chosen.localEndDate,
        timezone: ZONE,
        resourceSelections: [{ resourceTypeId: STAFF, selectionMethod: "ANY_RESOURCE" }],
        location: { ...place?.id ? { id: place.id } : {}, ...place?.name ? { name: place.name } : {}, locationType: "OWNER_BUSINESS" }
      } } },
      participantNotification: { notifyParticipants: true, metadata: { channels: "EMAIL,SMS" } },
      sendSmsReminder: true,
      formSubmission
    });
    held.booking = created.booking.id;
    held.contact = created.booking.contactDetails;
  }
  if (!held.cart) {
    const c = held.contact || {}, customerInfo = {};
    for (const k of ["firstName", "lastName", "phone", "email"]) if (c[k]) customerInfo[k] = c[k];
    const cart = await wix("/ecom/v2/carts", {
      catalogItems: [{ quantity: 1, catalogReference: { catalogItemId: held.booking, appId: BOOKINGS_APP } }],
      cart: { source: { channelType: "WEB" }, ...chosen.location?.id ? { businessInfo: { locationId: chosen.location.id } } : {}, ...Object.keys(customerInfo).length ? { customerInfo } : {} }
    });
    held.cart = cart.id || cart.cart.id;
  }
  await wix(`/ecom/v2/carts/${held.cart}/calculate`);
  const order = await wix(`/ecom/v2/carts/${held.cart}/place-order`);
  return { bookingId: held.booking, orderId: order.orderId || order.order?.id };
}
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  status.textContent = "";
  if (!valid()) return;
  if (!chosen) {
    status.textContent = "Please choose a day and a time first.";
    days.querySelector("input")?.focus();
    return;
  }
  const label = button.firstChild;
  button.disabled = true;
  label.textContent = "Booking… ";
  try {
    const result = await book();
    track("Purchase", {
      origin: "Bookings",
      id: result.orderId,
      orderId: result.orderId,
      bookingId: result.bookingId,
      revenue: 0,
      currency: "NZD",
      contents: [{ id: SERVICE, name: NAME, category: "Assessment & Trial", price: 0, currency: "NZD", quantity: 1, productType: "SERVICE" }]
    });
    const names = [form.elements.short_answe_your_dogs_name.value.trim(), ...otherDogs().map((d) => d.name)];
    const dogs = names.length > 1 ? names.slice(0, -1).join(", ") + " and " + names[names.length - 1] : names[0];
    $("bDoneText").textContent = `We’ll see ${dogs} on ${day(chosen.localStartDate, { weekday: "long", day: "numeric", month: "long" })} at ${clock(chosen.localStartDate)}, at 137 Wairau Road, Wairau Valley. A confirmation is on its way to ${form.elements.email.value.trim()}.`;
    form.hidden = true;
    $("bDone").hidden = false;
    $("bDoneTitle").focus();
    $("book").scrollIntoView({ block: "start" });
  } catch (error) {
    console.error(error);
    if (["SLOT_NOT_AVAILABLE", "SESSION_CAPACITY_EXCEEDED", "SCHEDULE_CAPACITY_EXCEEDED", "BOOKING_POLICY_VIOLATION"].includes(error.code)) {
      status.textContent = "Sorry, that time has just been taken. Please choose another one.";
      held = chosen = null;
      $("f-time").hidden = true;
      $("bDate").textContent = "Pick a day";
      $("bTime").textContent = "and a time that suits you";
      await refresh();
      days.querySelector("input")?.focus();
    } else status.textContent = "Your booking didn’t go through. Please try again, or call 0800 147 369 and we’ll book it for you.";
  }
  button.disabled = false;
  label.textContent = "Confirm booking ";
});
refresh();
