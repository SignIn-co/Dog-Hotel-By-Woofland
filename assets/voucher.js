// src/forms/dob.js
var gap = (date) => [...date.closest("[data-dob]").querySelectorAll("select")].find((s) => !s.value) || date.closest("[data-dob]").querySelector("select");

// src/forms/wix.js
var CLIENT = "4da7e192-c2f5-4c0c-a4c5-487e1fbfe428";
var KEY = "wix-visitor-" + CLIENT;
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
    const done2 = /* @__PURE__ */ new Set();
    for (const el2 of seen()) {
      if (done2.has(el2.name)) continue;
      done2.add(el2.name);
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

// src/forms/voucher.js
var $ = (id) => document.getElementById(id);
var form = $("voucherForm");
var days = $("vDays");
var status = $("vStatus");
var more = $("vMoreDogs");
var add = $("vAddDog");
var button = form.querySelector("button[type=submit]");
var API = `https://ops.woofland.app/vouchers/${form.dataset.offer}/`;
var OFF = Number(form.dataset.off);
var MOST = 4;
var CALL = "call 0800 147 369";
var valid = validation(form);
var say = (iso, options) => new Intl.DateTimeFormat("en-NZ", { timeZone: "UTC", ...options }).format(/* @__PURE__ */ new Date(iso + "T12:00:00Z")).replace(",", "");
var long = (iso) => say(iso, { weekday: "long", day: "numeric", month: "long" });
var el = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });
var and = (list) => list.length > 1 ? list.slice(0, -1).join(", ") + " and " + list[list.length - 1] : list[0];
function message(text) {
  days.replaceChildren(Object.assign(el("p", text), { className: "bload" }));
}
function draw(list) {
  const picked = form.elements.day?.value;
  days.replaceChildren(...list.map(({ date, open }) => {
    const label = document.createElement("label"), input = document.createElement("input"), span = document.createElement("span");
    label.className = "bday";
    Object.assign(input, { type: "radio", name: "day", value: date, required: true, disabled: !open, checked: open && date === picked });
    span.append(el("small", say(date, { weekday: "long" })), el("b", say(date, { day: "numeric", month: "short" })), el("small", open ? "Available" : "Full"));
    label.append(input, span);
    return label;
  }));
  if (picked && !form.elements.day?.value) $("vDate").textContent = "Pick a day";
  rest.hidden = list.length <= 10;
}
var rest = $("vRest");
rest.addEventListener("click", () => {
  days.classList.remove("vshort");
  rest.remove();
  days.querySelectorAll("input")[10]?.focus();
});
async function refresh() {
  try {
    const res = await fetch(API + "days/");
    if (!res.ok) throw new Error("Days failed: " + res.status);
    const offer = await res.json();
    if (offer.open) return draw(offer.days);
    message(offer.days.length ? `Every voucher day is full now. Please ${CALL} and we’ll see what we can do.` : "This offer has finished. Thank you to everyone who used it.");
    button.disabled = true;
  } catch (error) {
    console.error(error);
    message(`We couldn’t load the days. Please refresh the page, or ${CALL} and we’ll book it for you.`);
  }
}
var dogs = () => [...form.querySelectorAll("input[data-dog]")];
function count() {
  const n = dogs().length;
  $("vDogs").textContent = n;
  $("vOff").textContent = "$" + OFF * n;
  add.hidden = n >= MOST;
}
add.addEventListener("click", () => {
  const n = dogs().length + 1, box = document.createElement("div");
  box.innerHTML = $("vDogTpl").innerHTML.replaceAll("dogN", "dog" + n);
  const field = box.firstElementChild;
  more.append(field);
  count();
  field.querySelector("input").focus();
});
more.addEventListener("click", (event) => {
  if (!event.target.closest(".rmdog")) return;
  more.lastElementChild.remove();
  count();
  add.focus();
});
form.addEventListener("change", (event) => {
  if (event.target.name === "day") $("vDate").textContent = say(event.target.value, { weekday: "short", day: "numeric", month: "short" });
  status.textContent = "";
});
function done(results) {
  const at = (state) => results.filter((d) => d.state === state), names = (list) => and(list.map((d) => d.dog));
  const booked = at("booked"), checking = at("checking"), used = at("used"), lines = [];
  if (booked.length) lines.push(`${names(booked)} ${booked.length > 1 ? "are" : "is"} coming to daycare on ${long(booked[0].day)}, with $${OFF} off${booked.length > 1 ? " each" : ""}. Your confirmation and invoice will come by email.`);
  if (checking.length) lines.push(`We’re checking the details for ${names(checking)}. Our team will contact you soon to confirm ${long(checking[0].day)}.`);
  for (const dog of used) lines.push(`${dog.dog} has already used this voucher, for ${long(dog.day)}. To change the day, please ${CALL}.`);
  $("vDoneTitle").innerHTML = booked.length ? 'You’re <span class="it">booked in.</span>' : checking.length ? 'We’ve got <span class="it">your request.</span>' : 'Already <span class="it">booked.</span>';
  $("vDoneText").replaceChildren(...lines.map((line) => el("p", line)));
  form.hidden = true;
  $("vDone").hidden = false;
  $("vDoneTitle").focus();
  $("voucher").scrollIntoView({ block: "start" });
}
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  status.textContent = "";
  if (!valid()) return;
  const value = (name) => form.elements[name].value.trim();
  if (!form.elements.day?.value) {
    status.textContent = "Please choose a day first.";
    days.querySelector("input:enabled")?.focus();
    return;
  }
  button.disabled = true;
  button.firstChild.textContent = "Booking… ";
  try {
    const res = await fetch(API + "book/", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
      day: form.elements.day.value,
      name: value("your_name"),
      email: value("email"),
      phone: phone(value("phone")),
      dogs: dogs().map((d) => d.value.trim()),
      website: value("website")
    }) });
    const answer = await res.json();
    if (answer.ok && answer.dogs.length) return done(answer.dogs);
    status.textContent = answer.error || `That didn’t go through. Please try again, or ${CALL}.`;
    if (!answer.ok) await refresh();
  } catch (error) {
    console.error(error);
    status.textContent = `That didn’t go through. Please try again, or ${CALL} and we’ll book it for you.`;
  } finally {
    button.disabled = false;
    button.firstChild.textContent = "Book this day ";
  }
});
count();
refresh();
