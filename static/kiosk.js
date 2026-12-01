/*
 * Kiosk screen logic (first tier). Owner: Bimal (directions screen: Deewash)
 *
 * The kiosk only shows things; all the work is done by the server:
 *   searchItem(name)    -> GET /api/search?q=name
 *   getDirections(item) -> GET /api/directions?kiosk=..&item=..
 *   touch floor plan    -> GET /api/areas/<id>/items
 *
 * Each kiosk is opened with its own id, e.g.  http://server:8000/?kiosk=KIOSK_2
 */
"use strict";

const IDLE_SECONDS = 60;               // SR-F6: return to the home screen after 60 s

// ---------- languages (UR-NF3) ----------
const STRINGS = {
  en: {
    title: "Visitor Guide", youAreHere: "You are here:", homeHeading: "What would you like to find?",
    homeSub: "Type the name of an object, an artist, or an exhibition.",
    searchPlaceholder: "For example: Gutenberg, Dickens, Mozart", search: "Search",
    explore: "Explore the floor plan", exploreSub: "Touch a room to see what is on display there.",
    restrooms: "Find the restrooms", restroomsSub: "Simple step-by-step directions.",
    popular: "Popular with visitors", resultsFor: "Results for", back: "Back", startOver: "Start over",
    largeText: "Larger text", contrast: "High contrast", notOnDisplay: "Not on display",
    showWay: "Show me the way", listen: "Listen", stop: "Stop", by: "By", date: "Date",
    materials: "Materials", exhibition: "Exhibition", location: "Where to find it",
    directionsTo: "Directions to", stepFree: "Step-free route (no stairs)",
    minutes: "About {n} min walk", readAloud: "Read directions aloud", seeOnPlan: "See the route on the floor plan",
    floorPlan: "Floor plan", nothingHere: "There are no listed objects in this area.",
    directionsHere: "Directions to here", closed: "Closed", loading: "Loading...",
    error: "Sorry, something went wrong. Please try again or ask a member of staff.",
    space: "Space", inArea: "Objects in this area", tapArea: "Touch any room on the plan.",
    noResults: "We could not find anything for “{q}”. Try a different word, or explore the floor plan.",
    noImage: "No picture is available for this object.", contentNote: "",
    usesStairs: "This route uses stairs.", delete: "Delete",
  },
  es: {
    title: "Guía para visitantes", youAreHere: "Usted está aquí:",
    homeHeading: "¿Qué le gustaría encontrar?",
    homeSub: "Escriba el nombre de un objeto, un artista o una exposición.",
    searchPlaceholder: "Por ejemplo: Gutenberg, Dickens, Mozart", search: "Buscar",
    explore: "Explorar el plano", exploreSub: "Toque una sala para ver lo que se exhibe allí.",
    restrooms: "Buscar los baños", restroomsSub: "Indicaciones sencillas paso a paso.",
    popular: "Populares entre los visitantes", resultsFor: "Resultados para", back: "Volver",
    startOver: "Empezar de nuevo", largeText: "Texto más grande", contrast: "Alto contraste",
    notOnDisplay: "No está en exhibición", showWay: "Muéstreme el camino", listen: "Escuchar",
    stop: "Detener", by: "Autor", date: "Fecha", materials: "Materiales", exhibition: "Exposición",
    location: "Dónde encontrarlo", directionsTo: "Cómo llegar a", stepFree: "Ruta sin escaleras",
    minutes: "Aprox. {n} min a pie", readAloud: "Leer las indicaciones en voz alta",
    seeOnPlan: "Ver la ruta en el plano", floorPlan: "Plano",
    nothingHere: "No hay objetos en esta zona.", directionsHere: "Cómo llegar aquí",
    closed: "Cerrado", loading: "Cargando...",
    error: "Lo sentimos, algo salió mal. Inténtelo de nuevo o pregunte al personal.",
    space: "Espacio", inArea: "Objetos en esta zona", tapArea: "Toque cualquier sala del plano.",
    noResults: "No encontramos nada para “{q}”. Pruebe otra palabra o explore el plano.",
    noImage: "No hay imagen disponible para este objeto.",
    contentNote: "Las descripciones y las indicaciones se muestran en inglés.",
    usesStairs: "Esta ruta usa escaleras.", delete: "Borrar",
  },
};
const FLOOR_LABELS = {
  en: { 0: "Lower Level", 1: "Ground Floor", 2: "Upper Floor" },
  es: { 0: "Nivel inferior", 1: "Planta baja", 2: "Planta superior" },
};
const POPULAR = ["Gutenberg Bible", "Christmas Carol", "Mozart", "Rembrandt"];

const params = new URLSearchParams(window.location.search);
const state = {
  kioskId: params.get("kiosk") || "KIOSK_1",
  kiosk: null,
  lang: "en",
  accessible: false,
  history: [],          // previous screens, for the Back button
  current: null,        // {name, args}
  renderId: 0,          // stops an old, slow request from drawing over a newer screen
  query: "",
};
const main = document.getElementById("main");

// ---------- small helpers ----------
function t(key, vars) {
  let text = STRINGS[state.lang][key];
  if (text === undefined) text = STRINGS.en[key] || key;
  for (const name in vars || {}) text = text.replace("{" + name + "}", vars[name]);
  return text;
}

/* Build an HTML element safely (text is never treated as HTML). */
function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  setAttrs(node, attrs);
  appendAll(node, children);
  return node;
}
function svgEl(tag, attrs, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  setAttrs(node, attrs);
  appendAll(node, children);
  return node;
}
function setAttrs(node, attrs) {
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.setAttribute("class", value);
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
}
function appendAll(node, children) {
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
}

async function api(path) {
  const response = await fetch(path, { cache: "no-store" });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function floorLabel(floor) {
  return FLOOR_LABELS[state.lang][floor] || FLOOR_LABELS.en[floor] || "";
}

// ---------- navigation ----------
function go(name, args, remember = true) {
  stopSpeaking();
  if (remember && state.current) state.history.push(state.current);
  state.current = { name, args: args || {} };
  render();
}
function goBack() {
  stopSpeaking();
  state.current = state.history.pop() || { name: "home", args: {} };
  render();
}
function startOver(resetSettings) {
  stopSpeaking();
  state.history = [];
  state.query = "";
  state.accessible = false;
  if (resetSettings) {             // a new visitor gets the default screen
    setLanguage("en");
    setLargeText(false);
    setContrast(false);
  }
  state.current = { name: "home", args: {} };
  render();
}

function render() {
  const id = ++state.renderId;
  main.replaceChildren();
  const screens = { home: renderHome, results: renderResults, item: renderItem,
                    directions: renderDirections, plan: renderPlan };
  const screen = screens[state.current.name] || renderHome;
  Promise.resolve(screen(state.current.args, id)).catch((err) => {
    if (id !== state.renderId) return;
    console.error(err);
    main.replaceChildren(backButton(), el("p", { class: "notice", text: t("error") }));
  });
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
function stillCurrent(id) { return id === state.renderId; }
function showLoading() { main.replaceChildren(el("p", { class: "loading", text: t("loading") })); }
function backButton() {
  return el("button", { class: "btn secondary back", type: "button", onclick: goBack }, "← " + t("back"));
}

// ---------- home screen ----------
function renderHome() {
  const input = el("input", {
    type: "search", id: "search-input", value: state.query, placeholder: t("searchPlaceholder"),
    "aria-label": t("search"), autocomplete: "off", autocorrect: "off", spellcheck: "false",
    oninput: (e) => { state.query = e.target.value; },
  });
  const form = el("form", {
    class: "search-box", role: "search",
    onsubmit: (e) => { e.preventDefault(); runSearch(input.value); },
  }, input, el("button", { class: "btn", type: "submit" }, t("search")));

  main.replaceChildren(
    el("h1", { text: t("homeHeading") }),
    el("p", { class: "small", text: t("homeSub") }),
    form,
    onScreenKeyboard(input),
    el("div", { class: "home-grid" },
      el("button", { class: "tile", type: "button", onclick: () => go("plan", {}) },
        el("strong", { text: t("explore") }), el("span", { text: t("exploreSub") })),
      el("button", { class: "tile", type: "button",
                     onclick: () => go("directions", { area: "RESTROOMS", name: "Restrooms" }) },
        el("strong", { text: t("restrooms") }), el("span", { text: t("restroomsSub") }))),
    el("h3", { style: "margin-top:1.5rem", text: t("popular") }),
    el("div", { class: "chips" },
      POPULAR.map((q) => el("button", { class: "chip", type: "button", onclick: () => runSearch(q) }, q))),
  );
}

function runSearch(query) {
  query = (query || "").trim();
  if (!query) return;
  state.query = query;
  go("results", { q: query });
}

/* Touch keyboard, because kiosks have no physical keyboard. */
function onScreenKeyboard(input) {
  const rows = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"];
  const type = (text) => {
    input.value += text;
    state.query = input.value;
  };
  const keyboard = el("div", { class: "keyboard", "aria-hidden": "true" });
  rows.forEach((row, index) => {
    const line = el("div", { class: "krow" });
    for (const letter of row) {
      line.append(el("button", { class: "key", type: "button", tabindex: "-1",
                                 onclick: () => type(letter.toLowerCase()) }, letter));
    }
    if (index === 2) {
      line.append(el("button", { class: "key", type: "button", tabindex: "-1", "aria-label": t("delete"),
        onclick: () => { input.value = input.value.slice(0, -1); state.query = input.value; } }, "⌫"));
    }
    keyboard.append(line);
  });
  keyboard.append(el("div", { class: "krow" },
    el("button", { class: "key wide", type: "button", tabindex: "-1", onclick: () => type(" ") }, t("space")),
    el("button", { class: "key action", type: "button", tabindex: "-1",
                   onclick: () => runSearch(input.value) }, t("search"))));
  return keyboard;
}

// ---------- search results ----------
async function renderResults(args, id) {
  showLoading();
  const data = await api("/api/search?q=" + encodeURIComponent(args.q));
  if (!stillCurrent(id)) return;
  const heading = el("h2", {}, t("resultsFor") + " “" + data.query + "”");
  if (data.results.length === 0) {
    main.replaceChildren(backButton(), heading,
      el("div", { class: "empty" },
        el("p", { text: t("noResults", { q: data.query }) }),
        el("button", { class: "btn", type: "button", onclick: () => go("plan", {}) }, t("explore"))));
    return;
  }
  main.replaceChildren(backButton(), heading,
    el("ul", { class: "results" }, data.results.map((item) => el("li", {}, resultCard(item)))));
}

function resultCard(item) {
  return el("button", { class: "result", type: "button", onclick: () => go("item", { id: item.id }) },
    item.thumbnail ? el("img", { class: "thumb", src: item.thumbnail, alt: "" }) : el("span", { class: "thumb" }),
    el("span", {},
      el("span", { class: "title", text: item.title }),
      el("span", { class: "meta", text: [item.creator, item.date_made].filter(Boolean).join(", ") }),
      item.on_display
        ? el("span", { class: "meta", text: item.area_name + " · " + floorLabel(floorOf(item)) })
        : el("span", { class: "badge", text: t("notOnDisplay") })));
}
function floorOf(item) {
  // floor_name from the server is English; map it back to the floor number for translation.
  for (const [num, name] of Object.entries(FLOOR_LABELS.en)) if (name === item.floor_name) return num;
  return "";
}

// ---------- item details (UR-F3) ----------
async function renderItem(args, id) {
  showLoading();
  const item = await api("/api/items/" + args.id);
  if (!stillCurrent(id)) return;

  const images = item.media.filter((m) => m.kind === "image");
  const picture = images.length
    ? el("img", { class: "hero", src: images[0].url, alt: images[0].caption || item.title })
    : el("div", { class: "noimg", text: t("noImage") });

  const extraMedia = item.media.filter((m) => m.kind !== "image").map((m) =>
    el("figure", { style: "margin:0" },
      m.kind === "audio"
        ? el("audio", { controls: true, preload: "none", src: m.url })
        : el("video", { controls: true, preload: "metadata", src: m.url }),
      m.caption ? el("figcaption", { class: "small", text: m.caption }) : null));

  const facts = el("dl", { class: "facts" });
  const addFact = (label, value) => { if (value) facts.append(el("dt", { text: label }), el("dd", { text: value })); };
  addFact(t("by"), item.creator);
  addFact(t("date"), item.date_made);
  addFact(t("materials"), item.materials);
  addFact(t("exhibition"), item.exhibition);

  const speakText = [item.title, item.creator ? "By " + item.creator + "." : "", item.description].join(" ");
  const listenBtn = speakButton(t("listen"), speakText, "btn secondary");

  let whereBox;
  let actions;
  if (item.on_display) {
    whereBox = el("div", { class: "where" },
      el("strong", { text: t("location") }), el("br"),
      floorLabel(floorOf(item)) + " · " + item.area_name + (item.spot ? " — " + item.spot : ""));
    actions = el("div", { class: "row" },
      el("button", { class: "btn", type: "button",
                     onclick: () => go("directions", { item: item.id, name: item.title }) }, t("showWay") + " →"),
      listenBtn);
  } else {
    // DR-F2: no directions for items that are not on display.
    whereBox = el("div", { class: "notice" }, el("strong", { text: t("notOnDisplay") }), el("br"), item.status_note);
    actions = el("div", { class: "row" }, listenBtn);
  }

  main.replaceChildren(backButton(),
    el("div", { class: "item" },
      el("div", {}, picture, extraMedia),
      el("div", {},
        el("h1", { text: item.title }),
        facts, whereBox,
        el("p", { text: item.description }),
        t("contentNote") ? el("p", { class: "small", text: t("contentNote") }) : null,
        actions)));
}

// ---------- directions (UR-F4)  Owner: Deewash ----------
async function renderDirections(args, id) {
  showLoading();
  const query = new URLSearchParams({ kiosk: state.kioskId, accessible: state.accessible ? "1" : "0" });
  if (args.item) query.set("item", args.item);
  if (args.area) query.set("area", args.area);
  const result = await api("/api/directions?" + query.toString());
  if (!stillCurrent(id)) return;

  const toggle = el("button", {
    class: "toggle", type: "button", "aria-pressed": String(state.accessible),
    onclick: () => { state.accessible = !state.accessible; go("directions", args, false); },
  }, el("span", { class: "box" }), t("stepFree"));

  if (!result.ok) {
    main.replaceChildren(backButton(),
      el("h2", { text: t("directionsTo") + " " + args.name }),
      el("p", { class: "notice", text: result.message }),
      result.reason === "no_route" ? toggle : null);
    return;
  }

  const steps = el("ol", { class: "steps" }, result.steps.map((step, i) =>
    el("li", { class: i === result.steps.length - 1 ? "arrive" : null, text: step })));
  const spoken = result.steps.map((s, i) => "Step " + (i + 1) + ". " + s).join(" ");

  main.replaceChildren(backButton(),
    el("h2", { text: t("directionsTo") + " " + result.to }),
    el("p", { class: "small" },
      t("minutes", { n: result.minutes }) + " · " + floorLabel(floorFromName(result.to_floor)) +
      (result.uses_stairs ? " · " + t("usesStairs") : "")),
    el("div", { class: "row" }, toggle, speakButton(t("readAloud"), spoken, "btn secondary")),
    steps,
    t("contentNote") ? el("p", { class: "small", text: t("contentNote") }) : null,
    el("button", { class: "btn secondary", type: "button",
      onclick: () => go("plan", { highlight: result.area_ids, select: result.area_ids[result.area_ids.length - 1] }) },
      t("seeOnPlan")));
}
function floorFromName(name) {
  for (const [num, label] of Object.entries(FLOOR_LABELS.en)) if (label === name) return num;
  return "";
}

// ---------- floor plan (UR-F2) ----------
async function renderPlan(args, id) {
  showLoading();
  const data = await api("/api/areas");
  if (!stillCurrent(id)) return;
  const areas = data.areas;
  const kioskArea = state.kiosk ? state.kiosk.area_id : null;
  const highlight = args.highlight || [];
  const selected = args.select || null;
  const selectedArea = areas.find((a) => a.id === selected);
  const floor = args.floor !== undefined ? args.floor
    : selectedArea ? selectedArea.floor
    : (areas.find((a) => a.id === kioskArea) || { floor: 1 }).floor;

  const floors = [...new Set(areas.map((a) => a.floor))].sort((a, b) => b - a);
  const tabs = el("div", { class: "tabs", role: "tablist" }, floors.map((f) =>
    el("button", { class: "tab", type: "button", role: "tab", "aria-selected": String(f === floor),
      onclick: () => go("plan", { floor: f, highlight, select: null }, false) }, floorLabel(f))));

  const panel = el("div", { class: "panel", "aria-live": "polite" }, el("p", { text: t("tapArea") }));
  const svg = drawPlan(areas.filter((a) => a.floor === floor), kioskArea, highlight, selected,
                       (areaId) => go("plan", { floor, highlight, select: areaId }, false));

  main.replaceChildren(backButton(), el("h2", { text: t("floorPlan") }), tabs,
    el("div", { class: "plan-wrap" }, svg, panel));

  if (selected && selectedArea && selectedArea.floor === floor) {
    const info = await api("/api/areas/" + selected + "/items");
    if (!stillCurrent(id)) return;
    fillAreaPanel(panel, info);
  }
}

function drawPlan(areas, kioskArea, highlight, selected, onPick) {
  const svg = svgEl("svg", { class: "plan", viewBox: "0 0 640 360", role: "group", "aria-label": t("floorPlan") },
    svgEl("defs", {},
      svgEl("pattern", { id: "closed-hatch", width: 10, height: 10, patternUnits: "userSpaceOnUse",
                         patternTransform: "rotate(45)" },
        svgEl("rect", { width: 10, height: 10, fill: "var(--closed)", stroke: "none" }),
        svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 10, stroke: "var(--muted)", "stroke-width": 2 }))));

  for (const area of areas) {
    const classes = ["area", "kind-" + area.kind];
    if (!area.open) classes.push("closed");
    if (highlight.includes(area.id)) classes.push("on-route");
    if (area.id === selected) classes.push("selected");
    const label = area.name + (area.open ? "" : ", " + t("closed"));
    const group = svgEl("g", { class: classes.join(" "), tabindex: "0", role: "button", "aria-label": label,
      onclick: () => onPick(area.id),
      onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(area.id); } } },
      svgEl("rect", { x: area.x, y: area.y, width: area.w, height: area.h, rx: 6 }));

    const lines = wrapLabel(area.name.replace(/\s*\(.*\)$/, ""), area.w);
    const lineHeight = 15;
    const extra = area.open ? 0 : 1;
    const top = area.y + area.h / 2 - ((lines.length + extra) * lineHeight) / 2 + 11;
    lines.forEach((line, i) => group.append(
      svgEl("text", { x: area.x + area.w / 2, y: top + i * lineHeight, "text-anchor": "middle" }, line)));
    if (!area.open) {
      group.append(svgEl("text", { class: "closed-label", x: area.x + area.w / 2,
        y: top + lines.length * lineHeight, "text-anchor": "middle" }, t("closed")));
    }
    svg.append(group);

    if (area.id === kioskArea) {
      svg.append(svgEl("g", { class: "you-are-here", "aria-hidden": "true" },
        // Drawn just ABOVE the room box so it never covers the room's name.
        svgEl("circle", { cx: area.x + 8, cy: area.y - 10, r: 7 }),
        svgEl("text", { x: area.x + 19, y: area.y - 6 }, state.lang === "es" ? "Usted está aquí" : "You are here")));
    }
  }
  return svg;
}

function wrapLabel(text, width) {
  const maxChars = Math.max(5, Math.floor((width - 10) / 7.2));
  const lines = [];
  let line = "";
  for (const word of text.split(" ")) {
    if (line && (line + " " + word).length > maxChars) { lines.push(line); line = word; }
    else line = line ? line + " " + word : word;
  }
  if (line) lines.push(line);
  return lines;
}

function fillAreaPanel(panel, info) {
  const area = info.area;
  const items = info.items;
  panel.replaceChildren(el("h3", { text: area.name }), el("p", { class: "small", text: floorLabel(floorFromName(area.floor_name)) }));
  if (!area.open) panel.append(el("p", { class: "notice", text: area.closed_text }));
  if (items.length) {
    panel.append(el("p", { text: t("inArea") }),
      el("ul", {}, items.map((item) => el("li", {},
        el("button", { type: "button", onclick: () => go("item", { id: item.id }) },
          item.title, item.on_display ? null : " (" + t("notOnDisplay") + ")")))));
  } else {
    panel.append(el("p", { class: "small", text: t("nothingHere") }));
  }
  if (area.open && (!state.kiosk || state.kiosk.area_id !== area.id)) {
    panel.append(el("button", { class: "btn", type: "button",
      onclick: () => go("directions", { area: area.id, name: area.name }) }, t("directionsHere")));
  }
}

// ---------- read aloud (UR-NF2) ----------
let speakingButton = null;
function speakButton(label, text, className) {
  const button = el("button", { class: className, type: "button" }, "♪ " + label);
  if (!("speechSynthesis" in window)) { button.disabled = true; return button; }
  button.addEventListener("click", () => {
    if (speakingButton === button) { stopSpeaking(); return; }
    stopSpeaking();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-US";          // content is curator-approved English (DR-NF4)
    utterance.rate = 0.9;
    utterance.onend = () => { if (speakingButton === button) stopSpeaking(); };
    speakingButton = button;
    button.textContent = "■ " + t("stop");
    button.dataset.label = label;
    window.speechSynthesis.speak(utterance);
  });
  return button;
}
function stopSpeaking() {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  if (speakingButton) {
    speakingButton.textContent = "♪ " + speakingButton.dataset.label;
    speakingButton = null;
  }
  document.querySelectorAll("audio, video").forEach((m) => m.pause());
}

// ---------- settings in the top bar ----------
function setLanguage(lang) {
  state.lang = lang;
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((node) => { node.textContent = t(node.dataset.i18n); });
  document.getElementById("btn-lang").textContent = lang === "en" ? "Español" : "English";
  showKioskName();
}
function setLargeText(on) {
  document.documentElement.classList.toggle("large", on);
  document.getElementById("btn-text").setAttribute("aria-pressed", String(on));
}
function setContrast(on) {
  document.documentElement.classList.toggle("contrast", on);
  document.getElementById("btn-contrast").setAttribute("aria-pressed", String(on));
}
function showKioskName() {
  const here = document.getElementById("here");
  here.replaceChildren();
  if (state.kiosk) here.append(t("youAreHere") + " ", el("strong", { text: state.kiosk.area_name }));
}

document.getElementById("btn-lang").addEventListener("click", () => {
  setLanguage(state.lang === "en" ? "es" : "en");
  render();
});
document.getElementById("btn-text").addEventListener("click", () =>
  setLargeText(!document.documentElement.classList.contains("large")));
document.getElementById("btn-contrast").addEventListener("click", () =>
  setContrast(!document.documentElement.classList.contains("contrast")));
document.getElementById("btn-home").addEventListener("click", () => startOver(false));

// ---------- idle timer (SR-F6) ----------
let idleTimer = null;
function resetIdleTimer() {
  clearTimeout(idleTimer);
  // Clear the last visitor's search and settings so the next visitor starts fresh.
  idleTimer = setTimeout(() => startOver(true), IDLE_SECONDS * 1000);
}
["pointerdown", "keydown", "input", "touchstart"].forEach((name) =>
  document.addEventListener(name, resetIdleTimer, { passive: true }));

// ---------- start ----------
async function init() {
  try {
    const data = await api("/api/kiosks");
    const kiosk = data.kiosks.find((k) => k.id === state.kioskId) || data.kiosks[0];
    if (kiosk) {
      state.kioskId = kiosk.id;
      const areas = await api("/api/areas");
      const area = areas.areas.find((a) => a.id === kiosk.area_id);
      state.kiosk = { ...kiosk, area_name: area ? area.name : "" };
    }
  } catch (err) {
    console.error(err);
  }
  setLanguage("en");
  startOver(true);
  resetIdleTimer();
}
init();
