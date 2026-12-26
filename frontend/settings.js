// Superuser settings page. The server enforces access; this file only draws what the API returns.
const settingsRoot = () => document.getElementById("settings-root");

function settingsPage() {
  return `<section class="section settings" id="settings-root"><p class="form-message">Loading settings…</p></section>`;
}

async function manageApi(path, options) {
  const response = await authedFetch(`manage/${path}`, options);
  const body = response.status === 204 ? {} : await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(response.status === 401 || response.status === 403 ? body.error?.message || "Sign in as a superuser to open settings." : formatApiError({ error: { message: body.error?.message } }));
    error.status = response.status;
    error.fields = body.error?.fields;
    throw error;
  }
  return body;
}

async function attachSettings([app, model, pk]) {
  const root = settingsRoot();
  if (!localStorage.getItem("qstl_access") || localStorage.getItem("qstl_role") !== "admin") { location.hash = "#/staff-login"; return; }
  const hash = location.hash;
  const stale = () => hash !== location.hash || !root.isConnected;
  try {
    const base = `${app}/${model}/`;
    if (!model) {
      const index = await manageApi("");
      if (!stale()) drawIndex(root, index);
    } else if (!pk) {
      await drawList(root, base, stale);
    } else {
      const record = await manageApi(`${base}${pk === "new" ? "new" : encodeURIComponent(pk)}/`);
      if (!stale()) drawRecord(root, base, pk, record);
    }
  } catch (error) {
    if (!stale()) root.innerHTML = `<p class="form-message error">${htmlEscape(error.message)}</p><a class="text-link" href="#/settings">Back to settings</a>`;
  }
}

function drawIndex(root, index) {
  const groups = Object.groupBy(index, item => item.group);
  root.innerHTML = `<h1>Site settings</h1><div class="settings-groups">${Object.entries(groups).map(([group, items]) => `<div><h3>${htmlEscape(group)}</h3>${items.map(item => `<a class="settings-row" href="#/settings/${item.app}/${item.model}"><span>${htmlEscape(item.title)}</span><span>${item.count}</span></a>`).join("")}</div>`).join("")}</div>`;
}

async function drawList(root, base, stale, query = "", page = 1) {
  const data = await manageApi(`${base}?${new URLSearchParams({ q: query, page })}`);
  if (stale()) return;
  const link = `#/settings/${base}`;
  root.innerHTML = `<a class="text-link" href="#/settings">All settings</a><h1>${htmlEscape(data.title)}</h1>
    <div class="settings-bar">
      ${data.searchable ? `<form id="settings-search"><input class="field" type="search" name="q" value="${htmlEscape(query)}" placeholder="Search" aria-label="Search"></form>` : ""}
      ${data.actions.map(action => `<button type="button" class="button button-light button-small" data-action="${htmlEscape(action.name)}">${htmlEscape(action.label)}</button>`).join("")}
      ${data.can_add ? `<a class="button button-dark button-small" href="${link}new">Add ${htmlEscape(data.singular)}</a>` : ""}
    </div>
    <div class="settings-table"><table><thead><tr>${data.actions.length ? "<th></th>" : ""}${data.columns.map(label => `<th>${htmlEscape(label)}</th>`).join("")}</tr></thead>
    <tbody>${data.rows.map(row => `<tr>${data.actions.length ? `<td><input type="checkbox" value="${htmlEscape(row.pk)}" aria-label="Select"></td>` : ""}${row.cells.map((cell, i) => `<td>${i ? htmlEscape(cell) : `<a href="${link}${encodeURIComponent(row.pk)}">${htmlEscape(cell)}</a>`}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
    ${data.rows.length ? "" : `<p class="empty-state">Nothing here yet.</p>`}
    <div class="settings-bar"><span>${data.total} total, page ${data.page} of ${data.pages}</span>
      ${data.page > 1 ? `<button type="button" class="page-button" data-go="${data.page - 1}">Previous</button>` : ""}
      ${data.page < data.pages ? `<button type="button" class="page-button" data-go="${data.page + 1}">Next</button>` : ""}</div>`;
  const reload = (q, p) => drawList(root, base, stale, q, p).catch(error => toast(error.message));
  root.querySelector("#settings-search")?.addEventListener("submit", event => { event.preventDefault(); reload(event.target.q.value, 1); });
  root.querySelectorAll("[data-go]").forEach(button => button.addEventListener("click", () => reload(query, button.dataset.go)));
  root.querySelectorAll("[data-action]").forEach(button => button.addEventListener("click", async () => {
    const ids = [...root.querySelectorAll("tbody input:checked")].map(input => input.value);
    if (!ids.length) return toast("Select at least one row.");
    try {
      await manageApi(`${base}action/`, { method: "POST", body: JSON.stringify({ action: button.dataset.action, ids }) });
      reload(query, data.page);
    } catch (error) { toast(error.message); }
  }));
}

function inputFor(f) {
  if (f.type === "hidden") return `<input type="hidden" name="${f.name}" value="${htmlEscape(f.value)}">`;
  if (f.type === "readonly") return `<div class="form-field"><label>${htmlEscape(f.label)}</label><output>${htmlEscape(f.value)}</output></div>`;
  const attrs = `name="${f.name}" id="${f.name}" ${f.disabled ? "disabled" : ""} ${f.required && f.type !== "file" && f.type !== "checkbox" ? "required" : ""}`;
  let control;
  if (f.type === "textarea") control = `<textarea class="field" rows="4" ${attrs}>\n${htmlEscape(f.value)}</textarea>`;
  else if (f.type === "select" || f.type === "multiselect") {
    const chosen = [].concat(f.value).map(value => String(value).toLowerCase());
    control = `<select class="select" ${attrs} ${f.type === "multiselect" ? "multiple size=6" : ""}>${f.choices.map(([value, label]) => `<option value="${htmlEscape(value)}" ${chosen.includes(value.toLowerCase()) ? "selected" : ""}>${htmlEscape(label)}</option>`).join("")}</select>`;
  } else if (f.type === "checkbox") control = `<input type="checkbox" ${attrs} ${f.value ? "checked" : ""}>`;
  else if (f.type === "file") control = `${f.value ? `<span>Current: <a href="${htmlEscape(new URL(f.value, API_BASE).href)}" target="_blank" rel="noopener">view file</a>${f.required ? "" : ` <label><input type="checkbox" name="${f.name}-clear"> Remove</label>`}</span>` : ""}<input type="file" ${attrs}>`;
  else if (f.type === "datetime") control = `<input class="field" type="datetime-local" step="1" data-split ${attrs} value="${htmlEscape(f.value)}">`;
  else control = `<input class="field" type="${f.type}" ${f.type === "number" ? 'step="any"' : ""} ${attrs} value="${htmlEscape(f.value)}">`;
  return `<div class="form-field"><label for="${f.name}">${htmlEscape(f.label)}${f.required ? " *" : ""}</label>${control}${f.help ? `<small>${htmlEscape(f.help.replace(/<[^>]*>/g, " "))}</small>` : ""}</div>`;
}

function inlineRow(fields, group, label, isNew) {
  const remove = isNew ? `<button type="button" class="text-link" data-discard>Discard</button>` : group.can_delete ? `<label><input type="checkbox" name="${fields[0].name.replace(/-[^-]+$/, "")}-DELETE"> Remove</label>` : "";
  return `<fieldset><legend>${htmlEscape(label)}</legend>${fields.map(inputFor).join("")}${remove}</fieldset>`;
}

function drawRecord(root, base, pk, record) {
  const list = `#/settings/${base.slice(0, -1)}`;
  root.innerHTML = `<a class="text-link" href="${list}">Back to list</a><h1>${htmlEscape(record.title)}</h1>
    <form id="record-form" class="settings-form" novalidate>${record.fields.map(inputFor).join("")}
      ${record.inlines.map(group => `<div data-group="${group.prefix}"><h3>${htmlEscape(group.title)}</h3>
        ${Object.entries(group.management).map(([name, value]) => `<input type="hidden" name="${name}" value="${value}">`).join("")}
        <div data-rows>${group.rows.map(row => inlineRow(row.fields, group, row.label, false)).join("")}</div>
        ${group.can_add ? `<button type="button" class="button button-light button-small" data-add>Add row</button>` : ""}</div>`).join("")}
      <p class="form-message" id="record-message" role="alert"></p>
      <div class="settings-bar">${record.can_save ? `<button class="button button-dark" type="submit">Save</button>` : ""}
        ${record.can_delete ? `<button class="button button-light" type="button" id="record-delete">Remove</button>` : ""}</div>
    </form>
    ${record.can_set_password ? `<form id="password-form" class="settings-form"><h3>Set a new password</h3><input class="field" type="password" name="new_password1" placeholder="New password" autocomplete="new-password" required><input class="field" type="password" name="new_password2" placeholder="Repeat new password" autocomplete="new-password" required><button class="button button-light button-small">Set password</button></form>` : ""}`;
  const form = root.querySelector("#record-form");
  const message = root.querySelector("#record-message");

  record.inlines.forEach(group => {
    const box = root.querySelector(`[data-group="${group.prefix}"]`);
    box.querySelector("[data-add]")?.addEventListener("click", () => {
      const total = box.querySelector(`[name="${group.prefix}-TOTAL_FORMS"]`);
      const index = Number(total.value);
      const fields = group.blank.map(f => ({ ...f, name: f.name.replace("__prefix__", index) }));
      box.querySelector("[data-rows]").insertAdjacentHTML("beforeend", inlineRow(fields, group, "New row", true));
      total.value = index + 1;
    });
    // A discarded row is emptied; Django ignores the unchanged slot it leaves behind.
    box.addEventListener("click", event => {
      if (!event.target.matches("[data-discard]")) return;
      const row = event.target.closest("fieldset");
      row.querySelectorAll("input,select,textarea").forEach(el => { el.disabled = true; });
      row.hidden = true;
    });
  });

  Object.entries(record.prepopulated).forEach(([target, sources]) => {
    const slug = form.elements[target];
    sources.forEach(source => form.elements[source]?.addEventListener("input", () => {
      slug.value = sources.map(s => form.elements[s].value).join(" ").toLowerCase().trim().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    }));
  });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const data = new FormData(form);
    form.querySelectorAll("[data-split]:not(:disabled)").forEach(input => {
      const [date = "", time = ""] = input.value.split("T");
      data.delete(input.name);
      data.set(`${input.name}_0`, date);
      data.set(`${input.name}_1`, time);
    });
    message.className = "form-message";
    message.textContent = "Saving…";
    try {
      const saved = await manageApi(`${base}${pk === "new" ? "new" : encodeURIComponent(pk)}/`, { method: "POST", body: data });
      servicesLoaded = teamLoaded = productsLoaded = false; // public pages refetch
      toast("Saved.");
      const next = `${list}/${encodeURIComponent(saved.pk)}`;
      if (location.hash === next) render(); else location.hash = next;
    } catch (error) {
      message.classList.add("error");
      message.textContent = [error.message, ...Object.entries(error.fields || {}).map(([key, errors]) => `${key === "__all__" ? "" : `${key}: `}${errors.join(" ")}`)].join(" ");
    }
  });

  root.querySelector("#record-delete")?.addEventListener("click", async event => {
    const button = event.currentTarget;
    const url = `${base}${encodeURIComponent(pk)}/`;
    try {
      if (!button.dataset.confirmed) {
        const { will_delete } = await manageApi(`${url}?preview=1`, { method: "DELETE" });
        message.textContent = `This permanently removes ${Object.entries(will_delete).map(([name, count]) => `${count} ${name}`).join(", ")}.`;
        button.dataset.confirmed = "1";
        button.textContent = "Confirm removal";
        return;
      }
      await manageApi(url, { method: "DELETE" });
      servicesLoaded = teamLoaded = productsLoaded = false;
      toast("Removed.");
      location.hash = list;
    } catch (error) {
      message.className = "form-message error";
      message.textContent = error.message;
    }
  });

  root.querySelector("#password-form")?.addEventListener("submit", async event => {
    event.preventDefault();
    const target = event.currentTarget;
    try {
      await manageApi(`${base}${encodeURIComponent(pk)}/password/`, { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(target))) });
      target.reset();
      toast("Password updated.");
    } catch (error) {
      toast([error.message, ...Object.values(error.fields || {}).flat()].join(" "));
    }
  });
}
