// Home: the summary of every group, from GET /api/dashboard.
const box = document.getElementById("dashboard");

function stat(label, value, cls) {
  return h("div", { class: "stat" }, h("span", { class: "muted" }, label), h("strong", { class: cls }, value));
}

function totalsSection(totals) {
  return totals.map((t) => h("section", { class: "stack", "aria-label": `Totals in ${t.currency}` },
    h("div", { class: "stats" },
      stat("You are owed", `+${money(t.owed_cents, t.currency)}`, "owed"),
      stat("You owe", `−${money(t.owe_cents, t.currency)}`, "owe"),
      stat("Net balance", signed(t.net_cents, t.currency), t.net_cents > 0 ? "owed" : t.net_cents < 0 ? "owe" : ""))));
}

function monthSection(rows) {
  const top = Math.max(...rows.map((r) => r.cents), 1);
  return h("section", { class: "card stack", "aria-labelledby": "month-title" },
    h("h2", { id: "month-title" }, "Your share this month"),
    rows.length
      ? h("ul", { class: "bars" }, rows.map((r) => h("li", { class: "stack", style: "gap: var(--space-4)" },
          h("span", { class: "row", style: "justify-content: space-between" },
            h("span", { class: "capitalize" }, r.category), h("strong", { style: "color: var(--text-strong)" }, money(r.cents, r.currency))),
          h("span", { class: "bar-track", "aria-hidden": "true" },
            h("span", { class: "bar-fill", style: `display: block; width: ${Math.round((r.cents / top) * 100)}%` })))))
      : h("p", { class: "muted" }, "Nothing spent yet this month."));
}

function groupsSection(groups) {
  return h("section", { class: "stack", "aria-labelledby": "groups-title" },
    h("h2", { id: "groups-title" }, "Your groups"),
    h("ul", { class: "list" }, groups.map((g) => {
      const b = balanceText(g.balance_cents, g.currency);
      return h("li", {}, h("a", { class: "item", href: `/groups/${g.id}` },
        h("span", { class: "badge" }, icon(g.kind)),
        h("span", { class: "item-main" }, h("strong", {}, g.name), h("span", { class: "muted" }, g.kind === "trip" ? "Trip" : "Flat")),
        h("span", { class: `item-end ${b.cls}` }, b.text)));
    })));
}

function recentSection(recent) {
  return h("section", { class: "stack", "aria-labelledby": "recent-title" },
    h("h2", { id: "recent-title" }, "Latest expenses"),
    recent.length
      ? h("ul", { class: "list" }, recent.map((e) => h("li", { class: "item" },
          h("span", { class: "badge" }, icon(e.kind === "repayment" ? "balance" : "expense")),
          h("span", { class: "item-main" }, h("strong", {}, e.description),
            h("span", { class: "muted" }, `${e.group_name} · ${e.payer_email.split("@")[0]} paid · ${new Date(e.spent_on + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" })}`)),
          h("span", { class: "item-end" }, h("strong", { style: "color: var(--text-strong)" }, money(e.amount_cents, e.currency))))))
      : h("p", { class: "muted" }, "No expenses yet in your groups."));
}

(async () => {
  renderSidebar();  // in parallel with the dashboard, not after it
  skeletons(box, 4);
  try {
    const [me, data] = await Promise.all([api("GET", "/api/auth/me"), api("GET", "/api/dashboard")]);
    document.getElementById("who").textContent = `Signed in as ${me.email}`;
    if (!data.groups.length) {
      box.replaceChildren(h("div", { class: "empty stack" },
        h("p", {}, "You are not in any group yet. Create a shared flat or a trip, or open the invite link a friend sent you."),
        h("div", { class: "row" },
          h("a", { class: "btn btn-primary", href: "/groups?kind=flat#new" }, "New flat"),
          h("a", { class: "btn", href: "/groups?kind=trip#new" }, "New trip"))));
    } else {
      box.replaceChildren(...totalsSection(data.totals),
        h("div", { class: "dash-grid" }, monthSection(data.this_month), groupsSection(data.groups)), recentSection(data.recent));
    }
  } catch (e) {
    box.replaceChildren();
    showError(document.getElementById("page-error"), e.message);
  } finally {
    box.removeAttribute("aria-busy");
  }
})();
