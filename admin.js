const API = (localStorage.getItem("qstl_api_base") || "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");
const TABS = { products: "Products", "product-images": "Product images", categories: "Categories", services: "Services", team: "Team", users: "Users" };
const RELATIONS = { category: "categories", product: "products" };
const $ = id => document.getElementById(id);
const el = (tag, props = {}) => Object.assign(document.createElement(tag), props);
const label = item => item.name || item.title || item.email || item.alt_text || `Image ${item.id}`;
let tab = "products";

async function api(path, options = {}, retry = true) {
  const response = await fetch(`${API}/${path}`, { ...options, headers: { ...options.headers, Authorization: `Bearer ${localStorage.getItem("qstl_access")}` } });
  if (response.status === 401 && retry) {
    const r = await fetch(`${API}/admin-auth/refresh/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh: localStorage.getItem("qstl_refresh") }) });
    if (r.ok) {
      const t = await r.json();
      localStorage.setItem("qstl_access", t.access);
      localStorage.setItem("qstl_refresh", t.refresh);
      return api(path, options, false);
    }
  }
  const body = response.status === 204 ? {} : await response.json().catch(() => ({}));
  if (!response.ok) {
    const e = body.error || {};
    const fields = Object.entries(e.fields || {}).map(([k, v]) => `${k}: ${[v].flat().join(" ")}`);
    throw new Error([e.message || `Request failed (${response.status})`, ...fields].join(" "));
  }
  return body;
}

// Runs an action and shows any failure instead of losing it.
const run = async action => { try { $("msg").textContent = ""; await action(); } catch (e) { $("msg").textContent = e.message; } };

async function show(name) {
  tab = name;
  $("form").hidden = true;
  $("add").hidden = name === "users";
  [...$("tabs").children].forEach(b => b.toggleAttribute("aria-current", b.dataset.tab === name));
  $("list").replaceChildren();
  const items = await api(`admin/${name}/`);
  if (name !== tab) return;
  $("list").replaceChildren(...items.map(item => {
    const li = el("li");
    const state = item.is_published === false ? " (hidden)" : item.is_active === false ? " (inactive)" : "";
    li.append(el("span", { textContent: label(item) + state }));
    const button = (text, fn) => li.append(el("button", { textContent: text, onclick: () => run(fn) }));
    if (name === "users") {
      button(item.is_active ? "Suspend" : "Restore", async () => {
        await api(`admin/users/${item.id}/`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ is_active: !item.is_active }) });
        await show(name);
      });
    } else {
      button("Edit", () => edit(item));
      button("Delete", async () => {
        if (!confirm(`Delete ${label(item)}? This cannot be undone.`)) return;
        await api(`admin/${name}/${item.id}/`, { method: "DELETE" });
        await show(name);
      });
    }
    return li;
  }));
  if (!items.length) $("list").append(el("li", { textContent: "Nothing here yet." }));
}

// The form is built from the API's own field description.
async function edit(item) {
  const name = tab;
  const fields = (await api(`admin/${name}/`, { method: "OPTIONS" })).actions.POST;
  const form = $("form");
  form.replaceChildren(el("h2", { textContent: item ? `Edit ${label(item)}` : "Add new" }));
  for (const [key, f] of Object.entries(fields)) {
    if (f.read_only) continue;
    const value = item ? item[key] : undefined;
    const file = f.type.includes("upload");
    const json = f.type === "field" && !RELATIONS[key];
    let input;
    if (RELATIONS[key] || f.type === "choice") {
      const options = f.choices ? f.choices.map(c => [c.value, c.display_name]) : (await api(`admin/${RELATIONS[key]}/`)).map(x => [x.id, label(x)]);
      input = el("select");
      input.append(...options.map(([v, text]) => new Option(text, v)));
    } else if (json || (f.type === "string" && !f.max_length)) input = el("textarea", { rows: 3 });
    else input = el("input", { type: file ? "file" : f.type === "boolean" ? "checkbox" : ["integer", "decimal"].includes(f.type) ? "number" : "text", step: "any" });
    input.name = key;
    input.required = f.required && !file && f.type !== "boolean";
    if (f.type === "boolean") input.checked = value ?? ["is_active"].includes(key);
    else if (file) input.accept = "image/*";
    else if (value !== undefined) input.value = json ? JSON.stringify(value) : value ?? "";
    else if (key === "gst_rate") input.value = 18;
    else if (json) input.value = "{}";
    else if (["order", "stock"].includes(key)) input.value = 0;
    const wrap = el("label", { textContent: f.label + (json ? " (JSON)" : "") });
    wrap.append(input);
    form.append(wrap);
  }
  form.append(el("button", { textContent: "Save" }));
  form.onsubmit = event => {
    event.preventDefault();
    run(async () => {
      const data = new FormData(form);
      form.querySelectorAll("[type=checkbox]").forEach(c => data.set(c.name, c.checked));
      form.querySelectorAll("[type=file]").forEach(f => { if (!f.files.length) data.delete(f.name); });
      await api(`admin/${name}/${item ? `${item.id}/` : ""}`, { method: item ? "PATCH" : "POST", body: data });
      await show(name);
      $("msg").textContent = "Saved.";
    });
  };
  form.hidden = false;
  form.scrollIntoView();
}

run(async () => {
  $("django").href = `${new URL(API).origin}/django-admin/`;
  try { await api("admin-auth/session/"); }
  catch { throw new Error("Superuser access only. Go back to the website and use Staff sign in."); }
  $("tabs").append(...Object.entries(TABS).map(([key, text]) => {
    const b = el("button", { textContent: text, onclick: () => run(() => show(key)) });
    b.dataset.tab = key;
    return b;
  }));
  $("add").onclick = () => run(() => edit());
  $("app").hidden = false;
  await show(tab);
});
