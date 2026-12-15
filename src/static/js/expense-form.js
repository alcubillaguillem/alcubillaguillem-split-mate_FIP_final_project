// The "New expense" form with the receipt reader. Used on the group page (desktop) and on the add page (mobile).

// Same list as src/services/categories.py; the server checks it again.
const CATEGORY_NAMES = ["food", "rent", "utilities", "transport", "leisure", "other"];

function todayIso() {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function mountExpenseForm(container, { group, members, me, onSaved, openCamera }) {
  const status = h("p", { class: "muted", role: "status", "aria-live": "polite" });
  const message = h("p", { class: "alert", role: "alert" });
  const photo = h("input", { id: "photo", type: "file", accept: "image/jpeg,image/png,image/webp", capture: "environment", class: "visually-hidden" });
  const description = h("input", { id: "description", maxlength: "80", placeholder: "Mercadona", required: true });
  const amount = h("input", { id: "amount", inputmode: "decimal", placeholder: "0,00", required: true });
  const date = h("input", { id: "date", type: "date", value: todayIso(), max: todayIso(), required: true });
  const category = h("select", { id: "category" }, CATEGORY_NAMES.map((c) => h("option", { value: c }, c)));
  const tags = {};
  const label = (forId, text) => {
    tags[forId] = h("span", { class: "tag-suggested", hidden: true }, "suggested");
    return h("label", { for: forId }, h("span", {}, text), tags[forId]);
  };
  const boxes = members.map((m) => h("input", { type: "checkbox", value: m.id, checked: true }));
  const preview = h("span", { class: "muted" });
  const save = h("button", { class: "btn btn-primary", type: "submit" }, "Save expense");

  function markSuggested(input, on) {
    input.classList.toggle("suggested", on);
    tags[input.id].hidden = !on;
  }

  function updatePreview() {
    const cents = parseCents(amount.value);
    const ticked = boxes.filter((b) => b.checked).length;
    if (!cents || !ticked) { preview.textContent = "Tick who shares it"; return; }
    preview.textContent = `${money(Math.floor(cents / ticked), group.currency)} each · adds up to ${money(cents, group.currency)}`;
  }

  // The photo comes from the file picker (or the camera on a phone) or is dropped on the zone.
  async function readReceipt(file) {
    const body = new FormData();
    body.append("photo", file);
    status.textContent = "Reading the receipt…";
    save.disabled = true;
    try {
      const result = await api("POST", "/api/receipts/read", body);
      const s = result.suggestion;
      if (s.merchant) { description.value = s.merchant; markSuggested(description, true); }
      if (s.amount_cents) { amount.value = centsToInput(s.amount_cents); markSuggested(amount, true); }
      if (s.date) { date.value = s.date; markSuggested(date, true); }
      if (s.category) { category.value = s.category; markSuggested(category, true); }
      status.textContent = result.note || "Filled in from the receipt. Check every field before you save.";
      status.className = result.note ? "owe" : "owed";
    } catch (e) {
      status.textContent = e.message;
      status.className = "owe";
    } finally {
      save.disabled = false;
      photo.value = "";  // the photo is not kept anywhere
      updatePreview();
    }
  }
  photo.addEventListener("change", () => { if (photo.files.length) readReceipt(photo.files[0]); });

  for (const input of [description, amount, date, category]) {
    input.addEventListener("input", () => markSuggested(input, false));
  }
  amount.addEventListener("input", updatePreview);
  boxes.forEach((b) => b.addEventListener("change", updatePreview));

  const form = h("form", { class: "stack", novalidate: true },
    photo,
    h("label", {
      for: "photo", class: "item drop-zone",
      ondragover: (event) => event.preventDefault(),
      ondrop: (event) => { event.preventDefault(); if (event.dataTransfer.files.length) readReceipt(event.dataTransfer.files[0]); },
    },
      h("span", { class: "badge", style: "background: var(--owed); color: var(--on-accent)" }, icon("camera")),
      h("span", { class: "item-main" }, h("strong", {}, "Read a receipt photo"), h("span", { class: "muted" }, "Choose or drop a photo; the fields fill in as a suggestion"))),
    status, message,
    h("div", { class: "field" }, label("description", "What"), description),
    h("div", { class: "field" }, label("amount", `Amount (${group.currency})`), amount),
    h("div", { class: "row", style: "flex-wrap: nowrap" },
      h("div", { class: "field", style: "flex: 1" }, label("date", "Date"), date),
      h("div", { class: "field", style: "flex: 1" }, label("category", "Category"), category)),
    h("fieldset", {}, h("legend", {}, "Split equally between"),
      h("div", { class: "row" }, members.map((m, i) => h("label", { class: "chip-check" }, boxes[i], m.id === me.id ? "You" : m.email.split("@")[0]))),
      preview),
    save);

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    message.className = "alert";
    message.textContent = "";
    const cents = parseCents(amount.value);
    if (cents === null) { showError(message, "Type the amount like 12,50"); amount.focus(); return; }
    save.disabled = true;
    save.textContent = "Saving…";
    try {
      const expense = await api("POST", `/api/groups/${group.id}/expenses`, {
        description: description.value, amount_cents: cents, date: date.value, category: category.value,
        member_ids: boxes.filter((b) => b.checked).map((b) => Number(b.value)),
      });
      form.reset();
      date.value = todayIso();
      boxes.forEach((b) => { b.checked = true; });
      [description, amount, date, category].forEach((i) => markSuggested(i, false));
      status.textContent = "";
      showOk(message, `Saved: ${expense.description}, ${money(expense.amount_cents, group.currency)}.`);
      updatePreview();
      onSaved(expense);
    } catch (e) {
      showError(message, e.message);
    } finally {
      save.disabled = false;
      save.textContent = "Save expense";
    }
  });

  container.replaceChildren(h("h2", {}, "New expense"), form);
  updatePreview();
  if (openCamera) photo.click();
}
