"use strict";
// Same host as the page, port 8000. Change when the API is behind nginx.
const API = "http://127.0.0.1:8000";
let token = null;          // memory only: lost on refresh, never written to storage
let role = null;
let products = [];
const $ = (s) => document.querySelector(s);

// Build DOM nodes with textContent only. Never innerHTML: avoids XSS.
function h(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  Object.assign(e, props);
  kids.flat().forEach((k) => e.append(k));
  return e;
}
function say(text, err = false) {
  const m = $("#msg");
  m.textContent = text;
  m.className = err ? "err" : "";
}
async function api(path, opts = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers.Authorization = "Bearer " + token;
  const r = await fetch(API + path, { ...opts, headers });
  if (r.status === 204) return null;
  let d = null;
  try { d = await r.json(); } catch {}
  if (!r.ok) {
    if (r.status === 401 && token) logout("Session expired. Log in again.");
    const det = d && d.detail;
    throw new Error(typeof det === "string" ? det : det ? JSON.stringify(det) : "Error " + r.status);
  }
  return d;
}
const money = (v) => Number(v).toFixed(2);

// ---------- auth ----------
function show(id) {
  ["auth", "customer", "president"].forEach((s) => ($("#" + s).hidden = s !== id));
}
async function login() {
  const staff = $("#mode").value === "staff";
  try {
    const d = await api(staff ? "/auth_worker/login_worker" : "/auth_client/login_customer", {
      method: "POST",
      body: JSON.stringify({ email: $("#email").value, password: $("#password").value }),
    });
    token = d.access_token;
    $("#password").value = "";
    // UI only: the server checks the role on every request, not this value.
    role = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).role;
    $("#who").hidden = false;
    $("#whoText").textContent = role;
    say("");
    if (role === "customer") { show("customer"); await loadProducts(); await loadCart(); }
    else if (role === "president") { show("president"); buildTabs(); }
    else { show("auth"); say("Staff screens are president-only in this UI.", true); logout(); }
  } catch (e) { say(e.message, true); }
}
async function register() {
  try {
    await api("/auth_client/register", {
      method: "POST",
      body: JSON.stringify({ email: $("#email").value, phone_number: $("#phone").value, password: $("#password").value }),
    });
    say("Registered. You can log in now.");
  } catch (e) { say(e.message, true); }
}
function logout(text = "") {
  token = null; role = null;
  $("#who").hidden = true;
  show("auth");
  say(text, !!text);
}

// ---------- customer ----------
async function loadProducts() {
  products = await api("/products");
  renderProducts();
}
async function renderProducts() {
  const q = $("#search").value.trim().toLowerCase();
  const box = $("#products");
  box.replaceChildren();
  for (const p of products.filter((x) => (x.name + " " + x.category).toLowerCase().includes(q))) {
    const sel = h("select");
    const qty = h("input", { type: "number", min: 1, value: 1 });
    const btn = h("button", { textContent: "Add to cart", disabled: true });
    const card = h("div", { className: "card" },
      h("h3", { textContent: p.name }),
      h("div", { className: "muted", textContent: p.category }),
      h("div", { textContent: money(p.selling_price) + " TND" }),
      sel, qty, btn);
    box.append(card);
    api(`/link/${p.id}/stock`).then((rows) => {
      rows.filter((r) => r.quantity > 0).forEach((r) =>
        sel.append(h("option", { value: r.shop_id, textContent: `Shop #${r.shop_id} (${r.quantity} left)` })));
      if (!sel.options.length) sel.append(h("option", { textContent: "Out of stock" }));
      else btn.disabled = false;
    }).catch(() => {});
    btn.onclick = async () => {
      try {
        await api("/orders/cart/items", { method: "POST",
          body: JSON.stringify({ product_id: p.id, shop_id: Number(sel.value), quantity: Number(qty.value) }) });
        say("Added to cart.");
        loadCart();
      } catch (e) { say(e.message, true); }
    };
  }
}
async function loadCart() {
  const box = $("#cart");
  box.replaceChildren();
  let cart;
  try { cart = await api("/orders/cart"); }
  catch { box.append(h("p", { className: "muted", textContent: "Cart is empty." })); return; }
  box.append(h("div", { className: "muted", textContent: `Shop #${cart.shop_id}` }));
  const t = h("table");
  for (const i of cart.items) {
    const p = products.find((x) => x.id === i.object_id);
    const rm = h("button", { className: "secondary", textContent: "x" });
    rm.onclick = async () => {
      try { await api(`/orders/cart/items/${i.object_id}`, { method: "DELETE" }); loadCart(); }
      catch (e) { say(e.message, true); }
    };
    t.append(h("tr", {},
      h("td", { textContent: p ? p.name : "#" + i.object_id }),
      h("td", { textContent: i.quantity + " x " + money(i.unit_price) }),
      h("td", {}, rm)));
  }
  box.append(t, h("p", { textContent: "Total: " + money(cart.total) + " TND" }));
  const co = h("button", { textContent: "Checkout" });
  co.onclick = async () => {
    try {
      const o = await api("/orders/cart/checkout", { method: "POST" });
      say("Order placed.");
      showLastOrder(o.order_id);
      loadCart(); renderProducts();
    } catch (e) { say(e.message, true); }
  };
  box.append(co);
}
function showLastOrder(id) {
  const box = $("#lastOrder");
  box.replaceChildren();
  if (id == null) return;
  const b = h("button", { className: "secondary", textContent: `Cancel order #${id}` });
  b.onclick = async () => {
    try { await api(`/orders/${id}/cancel`, { method: "POST" }); say("Order cancelled."); box.replaceChildren(); renderProducts(); }
    catch (e) { say(e.message, true); }
  };
  box.append(h("p", { className: "muted", textContent: "Last order: #" + id }), b);
}

// ---------- president ----------
const STATS = {
  "Sales per shop": "/stats/shops",
  "Best shop": "/stats/best-shop",
  "Best products": "/stats/shops/best-products",
  "Best by revenue": "/stats/shops/best-products?by=revenue",
  "Monthly": "/stats/monthly",
};
function buildTabs() {
  const tabs = $("#tabs");
  tabs.replaceChildren();
  for (const [name, path] of Object.entries(STATS)) {
    const b = h("button", { className: "secondary tab", textContent: name });
    b.onclick = async () => {
      tabs.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      try { renderTable(await api(path)); say(""); }
      catch (e) { $("#statsOut").replaceChildren(); say(e.message, true); }
    };
    tabs.append(b);
  }
  tabs.firstChild.click();
}
function renderTable(data) {
  const rows = Array.isArray(data) ? data : [data];
  const out = $("#statsOut");
  out.replaceChildren();
  if (!rows.length) { out.append(h("p", { className: "muted", textContent: "No data." })); return; }
  const cols = Object.keys(rows[0]);
  const t = h("table", {}, h("tr", {}, cols.map((c) => h("th", { textContent: c }))));
  rows.forEach((r) => t.append(h("tr", {}, cols.map((c) => h("td", { textContent: String(r[c]) })))));
  out.append(t);
}

// ---------- wiring ----------
$("#loginBtn").onclick = login;
$("#registerBtn").onclick = register;
$("#logoutBtn").onclick = () => logout();
$("#search").oninput = renderProducts;
$("#password").onkeydown = (e) => { if (e.key === "Enter") login(); };
