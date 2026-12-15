// The group page: balance card, expenses grouped by week, balances, members, and the desktop "New expense" form.
const groupId = groupIdFromUrl();
let me = null;
let group = null;

document.getElementById("back").append(icon("back"));
document.getElementById("signout-mobile").append(icon("signout"));
document.getElementById("add-link").href = `/groups/${groupId}/add`;
document.getElementById("add-link").prepend(icon("add", 20));
document.getElementById("scan-link").href = `/groups/${groupId}/add?scan`;
document.getElementById("scan-link").append(icon("camera"));

// Mobile tabs. On desktop every panel is shown, so the tabs are hidden there.
const tabs = ["expenses", "balances", "members"];
for (const name of tabs) {
  document.getElementById(`tab-${name}`).addEventListener("click", () => {
    for (const other of tabs) {
      document.getElementById(`tab-${other}`).setAttribute("aria-selected", String(other === name));
      document.getElementById(`panel-${other}`).hidden = other !== name;
    }
  });
}

function weekLabel(isoDate) {
  const day = new Date(isoDate + "T00:00:00");
  const monday = new Date(day);
  monday.setDate(day.getDate() - ((day.getDay() + 6) % 7));
  const now = new Date();
  const thisMonday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - ((now.getDay() + 6) % 7));
  if (monday.getTime() === thisMonday.getTime()) return "This week";
  return "Week of " + monday.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}

function expenseItem(e) {
  const mine = e.shares[me.id] || 0;
  const paidByMe = e.payer_id === me.id;
  const net = (paidByMe ? e.amount_cents : 0) - mine;
  const effect = net > 0 ? { text: `you lent ${money(net, group.currency)}`, cls: "owed" }
    : net < 0 ? { text: `you borrowed ${money(-net, group.currency)}`, cls: "owe" }
    : { text: "not involved", cls: "muted" };
  const who = paidByMe ? "You paid" : `${e.payer_email.split("@")[0]} paid`;
  const actions = paidByMe ? h("button", {
    class: "link-btn", type: "button", "aria-label": `Delete ${e.description}`,
    onclick: () => removeExpense(e),
  }, "Delete") : null;
  return h("li", { class: "item" },
    h("span", { class: `badge${net < 0 ? " debt" : ""}` }, icon(e.kind === "repayment" ? "balance" : "expense")),
    h("span", { class: "item-main" }, h("strong", {}, e.description),
      h("span", { class: "muted" }, `${who} · ${e.category} · ${new Date(e.spent_on + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" })}`)),
    h("span", { class: "item-end" }, h("strong", { style: "color: var(--text-strong)" }, money(e.amount_cents, group.currency)),
      h("span", { class: effect.cls, style: "font-size: var(--text-13)" }, effect.text), actions));
}

async function removeExpense(e) {
  if (!confirm(`Delete "${e.description}"? The balances go back to how they were before it.`)) return;
  const message = document.getElementById("expenses-message");
  try {
    await api("DELETE", `/api/expenses/${e.id}`);
    showOk(message, `Deleted "${e.description}".`);
    await refresh();
  } catch (error) {
    showError(message, error.message);
  }
}

function renderExpenses(expenses) {
  const box = document.getElementById("expenses");
  box.removeAttribute("aria-busy");
  if (!expenses.length) {
    box.replaceChildren(h("p", { class: "empty" }, "No expenses yet. Add the first one, or read a receipt photo to fill the form for you."));
    return;
  }
  const weeks = new Map();
  for (const e of expenses) {
    const label = weekLabel(e.spent_on);
    if (!weeks.has(label)) weeks.set(label, []);
    weeks.get(label).push(e);
  }
  box.replaceChildren(...[...weeks].map(([label, items]) => h("section", { class: "stack", style: "gap: var(--space-8)" },
    h("h3", { class: "muted", style: "font-weight: 500; font-size: var(--text-13)" }, label),
    h("ul", { class: "list" }, items.map(expenseItem)))));
}

function renderBalances() {
  const mine = group.members.find((m) => m.id === me.id).balance_cents;
  const big = document.getElementById("my-balance");
  const b = balanceText(mine, group.currency);
  big.textContent = signed(mine, group.currency);
  big.className = `big-amount ${b.cls}`;
  const name = (m) => m.email.split("@")[0];
  const owing = group.members.filter((m) => m.balance_cents < 0).map(name);
  const owed = group.members.filter((m) => m.balance_cents > 0 && m.id !== me.id).map(name);
  document.getElementById("my-balance-note").textContent = mine > 0 ? `You are owed. Owing in this group: ${owing.join(", ")}`
    : mine < 0 ? `You owe. Owed in this group: ${owed.join(", ")}` : "You are settled up";
  document.getElementById("balance-card").removeAttribute("aria-busy");

  document.getElementById("balances").replaceChildren(...group.members.map((m) => {
    const mb = balanceText(m.balance_cents, group.currency);
    const label = m.balance_cents > 0 ? `+${money(m.balance_cents, group.currency)} is owed`
      : m.balance_cents < 0 ? `−${money(-m.balance_cents, group.currency)} owes` : "settled";
    return h("li", { class: "item" },
      h("span", { class: "item-main" }, h("strong", {}, m.id === me.id ? "You" : m.email)),
      h("span", { class: mb.cls }, label));
  }));
  document.getElementById("member-chips").replaceChildren(...group.members.map((m) => {
    const mb = balanceText(m.balance_cents, group.currency);
    return h("span", { class: "chip" }, `${m.id === me.id ? "You" : name(m)} `, h("span", { class: mb.cls }, signed(m.balance_cents, group.currency)));
  }));
  const total = group.members.reduce((sum, m) => sum + m.balance_cents, 0);
  document.getElementById("balances-sum").textContent = `All balances add up to ${money(total, group.currency)}.`;

  const others = group.members.filter((m) => m.id !== me.id);
  document.getElementById("repay-to").replaceChildren(...others.map((m) => h("option", { value: m.id }, m.email)));
  document.getElementById("repay-form").hidden = others.length === 0;
}

function renderMembers() {
  const owner = group.my_role === "owner";
  document.getElementById("members").replaceChildren(...group.members.map((m) => h("li", { class: "item" },
    h("span", { class: "item-main" }, h("strong", {}, m.id === me.id ? `${m.email} (you)` : m.email),
      h("span", { class: "muted" }, m.role === "owner" ? "Owner" : "Member")),
    owner && m.id !== me.id ? h("button", { class: "btn btn-quiet", type: "button", "aria-label": `Remove ${m.email}`,
      onclick: () => removeMember(m) }, "Remove") : null)));
  document.getElementById("invite-form").hidden = !owner;
  document.getElementById("share").hidden = !owner;
  document.getElementById("group-actions").replaceChildren(owner
    ? h("button", { class: "btn btn-danger", type: "button", onclick: deleteGroup }, "Delete group")
    : h("button", { class: "btn btn-danger", type: "button", onclick: leaveGroup }, "Leave group"));
}

async function removeMember(m) {
  if (!confirm(`Remove ${m.email} from ${group.name}?`)) return;
  const message = document.getElementById("members-message");
  try {
    await api("DELETE", `/api/groups/${groupId}/members/${m.id}`);
    showOk(message, `${m.email} is no longer in the group.`);
    await refresh();
  } catch (e) {
    showError(message, e.message);
  }
}

async function leaveGroup() {
  if (!confirm(`Leave ${group.name}?`)) return;
  try {
    await api("POST", `/api/groups/${groupId}/leave`);
    window.location.href = "/groups";
  } catch (e) {
    showError(document.getElementById("members-message"), e.message);
  }
}

async function deleteGroup() {
  if (!confirm(`Delete ${group.name} and all its expenses? This cannot be undone.`)) return;
  try {
    await api("DELETE", `/api/groups/${groupId}`);
    window.location.href = "/groups";
  } catch (e) {
    showError(document.getElementById("members-message"), e.message);
  }
}

document.getElementById("invite-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.getElementById("members-message");
  const input = document.getElementById("invite-email");
  try {
    const added = await api("POST", `/api/groups/${groupId}/members`, { email: input.value });
    showOk(message, `${added.email} is now in the group.`);
    input.value = "";
    await refresh();
  } catch (e) {
    showError(message, e.message);
  }
});

// Invite link: on a phone the system share sheet (WhatsApp, Telegram...), elsewhere copy to the clipboard.
document.getElementById("share-link").addEventListener("click", async () => {
  const message = document.getElementById("share-message");
  try {
    const invite = await api("POST", `/api/groups/${groupId}/invite-link`);
    document.getElementById("share-url").value = invite.url;
    document.getElementById("share-result").hidden = false;
    if (navigator.share) {
      await navigator.share({ title: "SplitMate", text: `Join ${group.name} on SplitMate`, url: invite.url }).catch(() => {});
    }
    showOk(message, "Link ready. Send it to your flatmate or friend.");
  } catch (e) {
    showError(message, e.message);
  }
});

document.getElementById("copy-link").addEventListener("click", async () => {
  const message = document.getElementById("share-message");
  try {
    await navigator.clipboard.writeText(document.getElementById("share-url").value);
    showOk(message, "Link copied.");
  } catch {
    document.getElementById("share-url").select();
    showError(message, "Could not copy automatically: the link is selected, copy it with Ctrl+C.");
  }
});

document.getElementById("repay-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.getElementById("repay-message");
  const cents = parseCents(document.getElementById("repay-amount").value);
  if (cents === null) { showError(message, "Type the amount like 12,50"); return; }
  try {
    await api("POST", `/api/groups/${groupId}/repayments`, { to_user_id: Number(document.getElementById("repay-to").value), amount_cents: cents });
    showOk(message, "Repayment recorded.");
    event.target.reset();
    await refresh();
  } catch (e) {
    showError(message, e.message);
  }
});

async function refresh() {
  const [detail, expenses] = await Promise.all([api("GET", `/api/groups/${groupId}`), api("GET", `/api/groups/${groupId}/expenses`)]);
  group = detail;
  const spentThisMonth = expenses.filter((e) => e.kind === "expense" && e.spent_on.slice(0, 7) === new Date().toISOString().slice(0, 7))
    .reduce((sum, e) => sum + e.amount_cents, 0);
  const meta = `${group.kind === "trip" ? "Trip" : "Flat"} · ${group.members.length} members · ${group.currency} · ${money(spentThisMonth, group.currency)} spent this month`;
  document.getElementById("meta").textContent = meta;
  document.getElementById("meta-mobile").textContent = `${group.members.length} members · ${group.currency}`;
  document.getElementById("title").textContent = group.name;
  document.title = `${group.name} · SplitMate`;
  renderExpenses(expenses);
  renderBalances();
  renderMembers();
  renderSidebar(groupId);
}

(async () => {
  skeletons(document.getElementById("expenses"));
  try {
    me = await api("GET", "/api/auth/me");
    await refresh();
    mountExpenseForm(document.getElementById("desktop-form"), { group, members: group.members, me, onSaved: refresh });
  } catch (e) {
    document.getElementById("expenses").replaceChildren();
    document.getElementById("title").textContent = "Group";
    showError(document.getElementById("page-error"), e.message);
  }
})();
