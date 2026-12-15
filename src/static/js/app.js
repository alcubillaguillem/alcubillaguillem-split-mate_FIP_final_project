// Shared helpers for every page: the one function that calls the API, DOM building, money, the sidebar.

// Calls the REST API. Throws an Error whose message is the server's readable sentence.
async function api(method, url, body) {
  const options = { method, headers: {} };
  if (body instanceof FormData) {
    options.body = body;
  } else if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Could not reach SplitMate. Check your connection and try again.");
  }
  if (response.status === 401 && !url.startsWith("/api/auth/")) {
    window.location.href = "/login";
    throw new Error("Sign in first");
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong. Try again.");
  return data;
}

// Builds an element: h("a", { href: "/x", class: "item" }, "text", child). Text is never parsed as HTML.
function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === false || value === null || value === undefined) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else el.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined && child !== false) el.append(child);
  }
  return el;
}

// An inline SVG icon from the one outline set (24 x 24, 1.75 px stroke).
const ICON_PATHS = {
  groups: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18.5 14.8c1.7.8 2.7 2.6 3 5.2"/>',
  expense: '<path d="M6 3h12v18l-2-1.5-2 1.5-2-1.5-2 1.5-2-1.5L6 21z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
  camera: '<path d="M4 8h3l1.5-2.5h7L17 8h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
  add: '<path d="M12 5v14M5 12h14"/>',
  balance: '<path d="M3 7h18v12H3z"/><path d="M3 7l2-3h12l2 3"/><path d="M16 13h2"/>',
  signout: '<path d="M14 4h5v16h-5"/><path d="M10 8l-4 4 4 4M6 12h10"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  home: '<path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-5h4v5"/>',
  flat: '<path d="M5 21V4h10v17"/><path d="M15 9h4v12"/><path d="M8 8h1M11 8h1M8 12h1M11 12h1M8 16h1M11 16h1"/><path d="M3 21h18"/>',
  trip: '<path d="M3 13l18-7-5 15-4-6z"/><path d="M12 15l4-5"/>',
  share: '<circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4"/>',
};
function icon(name, size = 22) {
  const span = document.createElement("span");
  span.setAttribute("aria-hidden", "true");
  span.style.display = "inline-flex";
  span.innerHTML = `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">${ICON_PATHS[name]}</svg>`;
  return span;
}

function money(cents, currency = "EUR") {
  // useGrouping "always": Spanish leaves 4-digit amounts ungrouped by default (1492,30 €), we want 1.492,30 €.
  return new Intl.NumberFormat("es-ES", { style: "currency", currency, useGrouping: "always" }).format(cents / 100);
}

// A balance always carries its sign and a label, so colour is never the only signal.
function balanceText(cents, currency) {
  if (cents > 0) return { text: `+${money(cents, currency)} you are owed`, cls: "owed" };
  if (cents < 0) return { text: `−${money(-cents, currency)} you owe`, cls: "owe" };
  return { text: "settled", cls: "muted" };
}

function signed(cents, currency) {
  if (cents > 0) return `+${money(cents, currency)}`;
  if (cents < 0) return `−${money(-cents, currency)}`;
  return money(0, currency);
}

// "12,34" or "12.34" -> 1234 cents; null when it is not an amount.
function parseCents(text) {
  const match = String(text).trim().replace(/\s|€/g, "").match(/^(\d+)(?:[.,](\d{1,2}))?$/);
  if (!match) return null;
  return Number(match[1]) * 100 + Number((match[2] || "0").padEnd(2, "0"));
}

function centsToInput(cents) {
  return (cents / 100).toFixed(2).replace(".", ",");
}

function skeletons(container, n = 3) {
  container.replaceChildren(...Array.from({ length: n }, () => h("div", { class: "skeleton", "aria-hidden": "true" })));
  container.setAttribute("aria-busy", "true");
}

function showError(el, message) {
  el.className = "alert alert-error";
  el.textContent = message;
}

function showOk(el, message) {
  el.className = "alert alert-ok";
  el.textContent = message;
}

function groupIdFromUrl() {
  return Number(window.location.pathname.split("/")[2]);
}

// The desktop side bar: my groups with my balance in each, New group, Sign out.
async function renderSidebar(currentGroupId) {
  const nav = document.getElementById("sidebar-groups");
  if (!nav) return;
  try {
    const groups = await api("GET", "/api/groups");
    nav.replaceChildren(...groups.map((g) => {
      const b = balanceText(g.balance_cents, g.currency);
      return h("a", { href: `/groups/${g.id}`, "aria-current": g.id === currentGroupId ? "page" : null },
        h("span", {}, g.name), h("span", { class: b.cls, style: "font-size: var(--text-13)" }, g.balance_cents ? signed(g.balance_cents, g.currency) : "settled"));
    }));
  } catch (error) {
    nav.replaceChildren(h("p", { class: "muted" }, error.message));
  }
}

// Home / Flats / Trips links (side bar and phone tab bar): an icon each, and the current one marked.
function markNav() {
  const kind = new URLSearchParams(location.search).get("kind") === "trip" ? "trip" : "flat";
  const current = location.pathname === "/home" ? "home" : location.pathname === "/groups" ? kind : null;
  for (const link of document.querySelectorAll("[data-nav]")) {
    link.prepend(icon(link.dataset.nav, 20));
    if (link.dataset.nav === current) link.setAttribute("aria-current", "page");
  }
}

// Where to go after signing in: only a path on this site (same rule as safe_next on the server).
function nextPath() {
  const next = new URLSearchParams(location.search).get("next") || "/home";
  return next.startsWith("/") && !next.startsWith("//") && !next.includes("\\") ? next : "/home";
}

async function signOut() {
  await api("POST", "/api/auth/logout");
  window.location.href = "/login";
}

document.addEventListener("click", (event) => {
  if (event.target.closest("[data-signout]")) signOut();
});

markNav();
