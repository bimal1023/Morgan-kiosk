// Staff content manager.
"use strict";

const views = ["login-view", "list-view", "edit-view"];
let areas = [];
let items = [];
let editingId = null;  // null while adding a new item

function show(viewId) {
  views.forEach((id) => { document.getElementById(id).hidden = id !== viewId; });
}

async function api(method, path, body) {
  const options = { method, headers: {}, cache: "no-store", credentials: "same-origin" };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && path !== "/api/staff/login") {
    showLogin();
    throw new Error(data.error || "Please log in.");
  }
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "text") node.textContent = value;
    else if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function areaName(id) {
  const area = areas.find((a) => a.id === id);
  return area ? area.name + " (" + area.floor_name + ")" : id;
}

function showLogin() {
  document.getElementById("who").replaceChildren();
  show("login-view");
}

document.getElementById("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const error = document.getElementById("login-error");
  error.textContent = "";
  try {
    const me = await api("POST", "/api/staff/login",
      { username: form.username.value, password: form.password.value });
    form.password.value = "";
    await startSession(me.username);
  } catch (err) {
    error.textContent = err.message;
  }
});

async function startSession(username) {
  const who = document.getElementById("who");
  who.replaceChildren("Logged in as " + username,
    el("button", { type: "button", onclick: logout }, "Log out"));
  const data = await api("GET", "/api/areas");
  areas = data.areas;
  const select = document.querySelector("#item-form select[name=area_id]");
  select.replaceChildren(el("option", { value: "" }, "Choose a location..."));
  for (const floorNum of Object.keys(data.floors).sort((a, b) => b - a)) {
    const group = el("optgroup", { label: data.floors[floorNum] });
    areas.filter((a) => String(a.floor) === floorNum)
         .forEach((a) => group.append(el("option", { value: a.id }, a.name)));
    select.append(group);
  }
  await loadItems();
}

async function logout() {
  await api("POST", "/api/staff/logout").catch(() => {});
  showLogin();
}

async function loadItems(message) {
  const data = await api("GET", "/api/staff/items");
  items = data.items;
  const rows = document.getElementById("item-rows");
  rows.replaceChildren(...items.map((item) => el("tr", {},
    el("td", { class: "title-cell", text: item.title }),
    el("td", { "data-label": "Accession no.", text: item.accession_number }),
    el("td", { "data-label": "Location", text: areaName(item.area_id) }),
    el("td", { "data-label": "On display", class: item.on_display ? null : "off", text: item.on_display ? "Yes" : "No" }),
    el("td", { "data-label": "Media", text: String(item.media.length) }),
    el("td", { class: "actions" },
      el("button", { type: "button", class: "secondary", onclick: () => openEditor(item) }, "Edit"),
      el("button", { type: "button", class: "danger", onclick: () => removeItem(item) }, "Delete")))));
  document.getElementById("list-message").textContent = message || "";
  show("list-view");
}

async function removeItem(item) {
  if (!window.confirm("Delete “" + item.title + "”? Kiosks will stop showing it. This cannot be undone.")) return;
  try {
    await api("DELETE", "/api/staff/items/" + item.id);
    await loadItems("Deleted “" + item.title + "”.");
  } catch (err) {
    window.alert(err.message);
  }
}

document.getElementById("btn-new").addEventListener("click", () => openEditor(null));
document.getElementById("btn-cancel").addEventListener("click", () => loadItems());

function openEditor(item) {
  editingId = item ? item.id : null;
  const form = document.getElementById("item-form");
  form.reset();
  document.getElementById("form-error").textContent = "";
  document.getElementById("edit-title").textContent = item ? "Edit “" + item.title + "”" : "Add a new item";
  const fields = ["title", "accession_number", "creator", "date_made", "materials", "exhibition",
                  "area_id", "spot", "description", "status_note"];
  fields.forEach((name) => { form[name].value = item ? item[name] : ""; });
  form.on_display.checked = item ? item.on_display : true;
  document.getElementById("media-section").hidden = !item;
  if (item) renderMedia(item);
  show("edit-view");
  form.title.focus();
}

document.getElementById("item-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const body = {};
  ["title", "accession_number", "creator", "date_made", "materials", "exhibition",
   "area_id", "spot", "description", "status_note"].forEach((name) => { body[name] = form[name].value; });
  body.on_display = form.on_display.checked;
  try {
    if (editingId === null) {
      const created = await api("POST", "/api/staff/items", body);
      await loadItems("Added “" + created.title + "”.");
    } else {
      const saved = await api("PUT", "/api/staff/items/" + editingId, body);
      await loadItems("Saved “" + saved.title + "”.");
    }
  } catch (err) {
    document.getElementById("form-error").textContent = err.message;
  }
});

function renderMedia(item) {
  const list = document.getElementById("media-list");
  document.getElementById("media-error").textContent = "";
  if (!item.media.length) {
    list.replaceChildren(el("li", { class: "hint", text: "No media yet." }));
    return;
  }
  list.replaceChildren(...item.media.map((m) => el("li", {},
    el("span", {}, el("strong", { text: m.kind }), " · " + m.file + (m.caption ? " · " + m.caption : ""),
      m.permission ? "" : el("span", { class: "off", text: "  (no permission - hidden from visitors)" })),
    el("button", { type: "button", class: "danger", onclick: () => removeMedia(m) }, "Remove"))));
}

async function refreshEditingItem() {
  const data = await api("GET", "/api/staff/items");
  items = data.items;
  const item = items.find((i) => i.id === editingId);
  if (item) renderMedia(item);
}

document.getElementById("media-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  try {
    await api("POST", "/api/staff/items/" + editingId + "/media", {
      kind: form.kind.value, file: form.file.value, caption: form.caption.value,
      permission: form.permission.checked,
    });
    form.reset();
    await refreshEditingItem();
  } catch (err) {
    document.getElementById("media-error").textContent = err.message;
  }
});

async function removeMedia(media) {
  if (!window.confirm("Remove " + media.file + " from this item?")) return;
  try {
    await api("DELETE", "/api/staff/media/" + media.id);
    await refreshEditingItem();
  } catch (err) {
    document.getElementById("media-error").textContent = err.message;
  }
}

const kiosk = new URLSearchParams(window.location.search).get("kiosk");
if (kiosk) document.getElementById("kiosk-link").href = "./?kiosk=" + encodeURIComponent(kiosk);

// Already logged in, or the server was started with --demo-login: skip the login form.
async function init() {
  for (const [method, path] of [["GET", "/api/staff/me"], ["POST", "/api/staff/demo-login"]]) {
    const response = await fetch(path, { method, cache: "no-store", credentials: "same-origin" }).catch(() => null);
    if (response && response.ok) return startSession((await response.json()).username);
  }
  showLogin();
}
init();
