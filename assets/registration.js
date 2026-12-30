(() => {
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
      const [day, month, year] = box.querySelectorAll("select"), date = box.querySelector("input[type=hidden]");
      const [thisYear, thisMonth, thisDay] = now();
      const update = () => {
        const y = Number(year.value), recent = y === thisYear;
        fill(month, MONTHS.slice(0, recent ? thisMonth : 12).map((name, i) => [i + 1, name]));
        const m = Number(month.value);
        const last = recent && m === thisMonth ? thisDay : m ? new Date(Date.UTC(y || 2024, m, 0)).getUTCDate() : 31;
        fill(day, Array.from({ length: last }, (_, i) => [i + 1, i + 1]));
        const value = y && m && day.value ? `${y}-${two(m)}-${two(day.value)}` : "";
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

  // src/forms/registration.js
  (() => {
    "use strict";
    const q = (selector, root = document) => root.querySelector(selector);
    const form = q("#reg-form");
    if (!form) return;
    const steps = Array.from(form.querySelectorAll(".reg-step"));
    const nav = Array.from(document.querySelectorAll("[data-step-nav]"));
    const error = q("#reg-error"), back = q("#reg-back"), next = q("#reg-next"), submit = q("#reg-submit");
    const file = form.elements.fileUpload_1, removeFile = q("#reg-remove-file"), fileLabel = q("#reg-file-label");
    let step = 0, reached = 0, busy = false;
    const preview = document.documentElement.dataset.registrationPreview === "true";
    const showError = (message) => {
      error.textContent = message;
      error.hidden = !message;
    };
    const requiredMessage = "Please complete the required fields before continuing.";
    birthdays(form);
    const fileError = () => file.files.length && (!["image/jpeg", "image/png", "image/webp"].includes(file.files[0].type) || file.files[0].size > 10 * 1024 * 1024) ? "Please choose a JPEG, PNG or WebP image up to 10 MB." : "";
    const displayFile = () => {
      const f = file.files[0];
      fileLabel.textContent = f ? f.name : "Choose an image";
      removeFile.hidden = !f;
      showError(fileError());
    };
    file.addEventListener("change", displayFile);
    removeFile.addEventListener("click", () => {
      file.value = "";
      displayFile();
      file.focus();
    });
    form.addEventListener("input", (e) => {
      e.target.removeAttribute("aria-invalid");
      if (e.target !== file) showError("");
    });
    const labels = [
      [["dropdown_1", "Service"], ["checkbox_1", "Transport"], ["firstName_1", "First name"], ["lastName_1", "Last name"], ["phone_1", "Phone"], ["email_2", "Email"], ["address_1", "Address"], ["text_6", "Emergency contact"], ["text_7", "Emergency phone"]],
      [["text_1", "Dog’s name"], ["text_2", "Breed"], ["date_2", "Date of birth"], ["text_4", "Weight (kg)"], ["radio_3", "Sex & desexing"], ["text_5", "Microchip"], ["text_9", "Council registration"]],
      [["radio_2", "Fully vaccinated"], ["fileUpload_1", "Vaccination record"], ["text_10", "Veterinary clinic"], ["text_8", "Medication"]]
    ];
    const choiceLabel = { "Dog daycare ": "Dog daycare", "Dog boarding": "Dog hotel", "Both dogdaycare and boarding": "Daycare & hotel", "Male": "Male – intact / not desexed", "Female": "Female – intact / not desexed", "Male (Neutered)": "Male – neutered", "Female (Spayed)": "Female – spayed" };
    function renderSummary() {
      const root = q("#reg-summary");
      root.replaceChildren();
      labels.forEach((group, i) => {
        const box = document.createElement("section");
        box.className = "reg-summary-group";
        const head = document.createElement("div");
        head.className = "reg-summary-head";
        const title = document.createElement("h3");
        title.textContent = ["Your details", "Your dog", "Health & care"][i];
        const edit = document.createElement("button");
        edit.type = "button";
        edit.textContent = "Edit";
        edit.setAttribute("aria-label", "Edit " + title.textContent);
        edit.addEventListener("click", () => showStep(i));
        head.append(title, edit);
        box.append(head);
        const list = document.createElement("dl");
        group.forEach(([name, label]) => {
          const field = form.elements[name];
          const value = name === "checkbox_1" ? field.checked ? "Yes" : "No" : name === "fileUpload_1" ? file.files[0]?.name || "Not provided" : field.value;
          const item = document.createElement("div"), dt = document.createElement("dt"), dd = document.createElement("dd");
          dt.textContent = label;
          dd.textContent = choiceLabel[value] || value || "Not provided";
          item.append(dt, dd);
          list.append(item);
        });
        box.append(list);
        root.append(box);
      });
    }
    function validate(index) {
      showError("");
      const fields = Array.from(steps[index].querySelectorAll("input,textarea"));
      fields.forEach((f) => {
        f.removeAttribute("aria-invalid");
        f.setCustomValidity("");
      });
      for (const field of fields) {
        if (field.closest("[data-dob]")) {
          for (const list of field.closest("[data-dob]").querySelectorAll("select")) list.value ? list.removeAttribute("aria-invalid") : list.setAttribute("aria-invalid", "true");
          if (field.value) continue;
          showError("Please choose the day, month and year your dog was born. An estimate is fine.");
          gap(field).focus();
          return false;
        }
        if (field.required && field.type !== "radio" && typeof field.value === "string" && !field.value.trim()) field.setCustomValidity(requiredMessage);
        if (field === form.elements.phone_1 && field.value && !/^\+?[\d\s().-]{6,50}$/.test(field.value)) field.setCustomValidity("Enter a valid phone number.");
        if (field === file && fileError()) field.setCustomValidity(fileError());
        if (!field.checkValidity()) {
          showError(field.validationMessage || requiredMessage);
          field.setAttribute("aria-invalid", "true");
          field.focus();
          field.reportValidity();
          return false;
        }
      }
      return true;
    }
    function showStep(index, scroll = true) {
      step = index;
      reached = Math.max(reached, index);
      steps.forEach((el, i) => el.hidden = i !== index);
      nav.forEach((el, i) => {
        el.disabled = i > reached;
        el.classList.toggle("reg-done", i < index);
        if (i === index) el.setAttribute("aria-current", "step");
        else el.removeAttribute("aria-current");
      });
      back.hidden = index === 0;
      next.hidden = index === steps.length - 1;
      submit.hidden = index !== steps.length - 1;
      q("#reg-progress-label").textContent = "Step " + (index + 1) + " of " + steps.length;
      q("#reg-progress-fill").style.width = (index + 1) / steps.length * 100 + "%";
      showError("");
      if (index === 3) renderSummary();
      if (scroll) {
        q("#reg-panel").scrollIntoView({ block: "start", behavior: "smooth" });
        q("h2", steps[index]).focus({ preventScroll: true });
      }
    }
    function goTo(index) {
      if (busy || index === step || index > reached) return;
      if (index > step) {
        for (let i = step; i < index; i++) {
          if (!validate(i)) {
            const msg = error.textContent;
            showStep(i);
            showError(msg);
            validate(i);
            return;
          }
        }
      }
      showStep(index);
    }
    nav.forEach((el, i) => el.addEventListener("click", () => goTo(i)));
    next.addEventListener("click", () => {
      if (validate(step)) showStep(step + 1);
    });
    back.addEventListener("click", () => {
      if (!busy) showStep(step - 1);
    });
    form.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target.tagName === "INPUT" && e.target.type !== "file" && step < 3) {
        e.preventDefault();
        next.click();
      }
    });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (busy || step !== 3) return;
      for (let i = 0; i < 3; i++) {
        if (!validate(i)) {
          showStep(i);
          validate(i);
          return;
        }
      }
      if (preview) {
        showError("Design preview only. No customer details have been sent or stored. The live Wix connection must be verified before release.");
        return;
      }
      busy = true;
      submit.disabled = back.disabled = true;
      submit.textContent = "Sending…";
      showError("");
      try {
        const data = new FormData(form);
        data.set("checkbox_1", String(form.elements.checkbox_1.checked));
        const res = await fetch("/api/dog-registration", { method: "POST", body: data, headers: { "X-Woofland-Registration": "1" }, credentials: "same-origin" });
        const result = await res.json().catch(() => ({}));
        if (!res.ok || !result.ok) throw new Error(result.message || "We couldn’t confirm your registration. Please try again or contact us.");
        form.hidden = true;
        const success = q("#reg-success");
        if (result.processing) {
          q("h2", success).textContent = "Registration received";
          q("p", success).textContent = "Your details have been sent for processing. Our team will be in touch. You can close this page.";
        }
        success.hidden = false;
        success.focus();
        q("#reg-panel").scrollIntoView({ behavior: "smooth", block: "start" });
        nav.forEach((el) => {
          el.disabled = true;
          el.classList.add("reg-done");
          el.removeAttribute("aria-current");
        });
        form.reset();
      } catch (err) {
        showError(err.message || "Could not send the form. Please contact Woofland.");
        q("#reg-fallback").hidden = false;
      } finally {
        busy = false;
        submit.disabled = back.disabled = false;
        submit.replaceChildren(document.createTextNode("Submit registration "), document.createElement("i"));
      }
    });
    showStep(0, false);
  })();
})();
