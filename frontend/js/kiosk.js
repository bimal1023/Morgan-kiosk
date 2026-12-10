// Kiosk screen. Open with ?kiosk=KIOSK_1 (or KIOSK_2, KIOSK_3).
"use strict";

const IDLE_SECONDS = 60;
const WARN_SECONDS = 10;  // countdown shown before the kiosk starts over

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
    minutes: "About {n} min walk", readAloud: "Read directions aloud",
    floorPlan: "Floor plan", nothingHere: "There are no listed objects in this area.",
    directionsHere: "Directions to here", closed: "Closed", loading: "Loading...",
    error: "Sorry, something went wrong. Please try again or ask a member of staff.",
    space: "Space", inArea: "Objects in this area", tapArea: "Touch any room on the plan.",
    noResults: "We could not find anything for “{q}”. Try a different word, or explore the floor plan.",
    noImage: "No picture is available for this object.", contentNote: "",
    usesStairs: "This route uses stairs.", delete: "Delete",
    objectsFound: "{n} objects", oneObject: "1 object", suggestions: "Suggestions",
    stillThere: "Are you still there?", idleBody: "This screen will start over in {n} seconds.",
    keepBrowsing: "Keep browsing", legend: "Key", legendGallery: "Gallery", legendRoom: "Historic room",
    legendLandmark: "Hall or entrance", legendService: "Shop, café, restrooms", legendGarden: "Garden",
    legendRoute: "Your route", legendHere: "You are here", allSteps: "All steps", oneStep: "One at a time",
    stepOf: "Step {n} of {total}", next: "Next", previous: "Previous",
    routeMap: "Route map", wholeRoute: "Whole route", showWholeRoute: "Show the whole route",
    tapStep: "Touch a step to see it on the map.", photoCredits: "Photo credits:", mapOf: "Map of the {floor}",
    elevator: "Elevator", legendStairs: "Stairs", legendStep: "Step number", legendDestination: "Destination",
    staff: "Staff",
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
    minutes: "Aprox. {n} min a pie", readAloud: "Leer las indicaciones en voz alta", floorPlan: "Plano",
    nothingHere: "No hay objetos en esta zona.", directionsHere: "Cómo llegar aquí",
    closed: "Cerrado", loading: "Cargando...",
    error: "Lo sentimos, algo salió mal. Inténtelo de nuevo o pregunte al personal.",
    space: "Espacio", inArea: "Objetos en esta zona", tapArea: "Toque cualquier sala del plano.",
    noResults: "No encontramos nada para “{q}”. Pruebe otra palabra o explore el plano.",
    noImage: "No hay imagen disponible para este objeto.",
    contentNote: "Las descripciones y las indicaciones se muestran en inglés.",
    usesStairs: "Esta ruta usa escaleras.", delete: "Borrar",
    objectsFound: "{n} objetos", oneObject: "1 objeto", suggestions: "Sugerencias",
    stillThere: "¿Sigue ahí?", idleBody: "Esta pantalla volverá al inicio en {n} segundos.",
    keepBrowsing: "Seguir explorando", legend: "Leyenda", legendGallery: "Galería", legendRoom: "Sala histórica",
    legendLandmark: "Vestíbulo o entrada", legendService: "Tienda, café, baños", legendGarden: "Jardín",
    legendRoute: "Su ruta", legendHere: "Usted está aquí", allSteps: "Todos los pasos", oneStep: "Paso a paso",
    stepOf: "Paso {n} de {total}", next: "Siguiente", previous: "Anterior",
    routeMap: "Mapa de la ruta", wholeRoute: "Ruta completa", showWholeRoute: "Ver la ruta completa",
    tapStep: "Toque un paso para verlo en el mapa.", photoCredits: "Créditos de las fotos:", mapOf: "Plano de {floor}",
    elevator: "Ascensor", legendStairs: "Escaleras", legendStep: "Número de paso", legendDestination: "Destino",
    staff: "Personal",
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
  history: [],
  current: null,
  renderId: 0,  // lets a slow, outdated request know not to draw over a newer screen
  query: "",
  stepMode: false,
};
const main = document.getElementById("main");

function t(key, vars) {
  let text = STRINGS[state.lang][key];
  if (text === undefined) text = STRINGS.en[key] || key;
  for (const name in vars || {}) text = text.replace("{" + name + "}", vars[name]);
  return text;
}

// Text children are always text nodes, never parsed as HTML.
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
  state.stepMode = false;
  hideIdleWarning();
  if (resetSettings) {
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
  main.dataset.screen = screens[state.current.name] ? state.current.name : "home";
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
// Like main.replaceChildren, but skips null children instead of printing "null".
function setScreen(...children) { main.replaceChildren(); appendAll(main, children); }
function backButton() {
  return el("button", { class: "btn secondary back", type: "button", onclick: goBack }, "← " + t("back"));
}

function renderHome() {
  const input = el("input", {
    type: "search", id: "search-input", value: state.query, placeholder: t("searchPlaceholder"),
    "aria-label": t("search"), autocomplete: "off", autocorrect: "off", spellcheck: "false",
    oninput: (e) => { state.query = e.target.value; updateSuggestions(suggest, input.value); },
  });
  const suggest = el("div", { class: "suggest", "aria-live": "polite" });
  const popular = el("div", { class: "popular" }, POPULAR.map((q) => popularCard(q, null)));
  const form = el("form", {
    class: "search-box", role: "search",
    onsubmit: (e) => { e.preventDefault(); runSearch(input.value); },
  }, input, el("button", { class: "btn", type: "submit" }, t("search")));

  main.replaceChildren(
    el("h1", { text: t("homeHeading") }),
    el("p", { class: "small", text: t("homeSub") }),
    form,
    suggest,
    onScreenKeyboard(input, () => updateSuggestions(suggest, input.value)),
    el("div", { class: "home-grid" },
      el("button", { class: "tile", type: "button", onclick: () => go("plan", {}) },
        el("strong", { text: t("explore") }), el("span", { text: t("exploreSub") })),
      el("button", { class: "tile", type: "button",
                     onclick: () => go("directions", { area: "RESTROOMS", name: "Restrooms" }) },
        el("strong", { text: t("restrooms") }), el("span", { text: t("restroomsSub") }))),
    el("h3", { style: "margin-top:1.5rem", text: t("popular") }),
    popular,
  );
  if (state.query) updateSuggestions(suggest, state.query);
  fillPopular(popular);
}

// Picture cards for the popular searches; plain buttons until the photos arrive.
function popularCard(label, item) {
  return el("button", { class: "pop-card", type: "button",
                        onclick: () => (item ? go("item", { id: item.id }) : runSearch(label)) },
    item && item.thumbnail ? el("img", { src: item.thumbnail, alt: "" }) : el("span", { class: "pop-img" }),
    el("span", { class: "pop-title", text: item ? item.title : label }),
    el("span", { class: "pop-meta", text: item ? (item.on_display ? item.area_name : t("notOnDisplay")) : "" }));
}
async function fillPopular(box) {
  const found = await Promise.all(POPULAR.map((q) =>
    api("/api/search?q=" + encodeURIComponent(q)).then((d) => d.results[0]).catch(() => null)));
  if (!box.isConnected) return;
  box.replaceChildren(...POPULAR.map((q, i) => popularCard(q, found[i])));
}

// Up to four live matches under the search box, after two letters.
let suggestTimer = null;
let suggestSeq = 0;
function updateSuggestions(box, value) {
  clearTimeout(suggestTimer);
  const q = value.trim();
  const seq = ++suggestSeq;
  if (q.length < 2) { box.replaceChildren(); return; }
  suggestTimer = setTimeout(async () => {
    try {
      const data = await api("/api/search?q=" + encodeURIComponent(q));
      if (seq !== suggestSeq || !box.isConnected) return;
      const top = data.results.slice(0, 4);
      box.replaceChildren(...(top.length ? [
        el("span", { class: "suggest-label", text: t("suggestions") }),
        ...top.map((item) => el("button", { class: "suggestion", type: "button",
          onclick: () => go("item", { id: item.id }) },
          el("span", {}, markMatches(item.title, q)),
          el("span", { class: "suggest-meta", text: item.on_display ? item.area_name : t("notOnDisplay") }))),
      ] : []));
    } catch (err) {
      if (seq === suggestSeq) box.replaceChildren();
    }
  }, 220);
}

// Wraps the searched words in <mark>. Returns text and nodes, never HTML strings.
function markMatches(text, query) {
  if (!text) return text;
  const words = (query || "").toLowerCase().split(/\s+/).filter((w) => w.length > 1)
    .map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!words.length) return text;
  const parts = text.split(new RegExp("(" + words.join("|") + ")", "ig"));
  return parts.map((part, i) => (i % 2 ? el("mark", { text: part }) : part));
}

function runSearch(query) {
  query = (query || "").trim();
  if (!query) return;
  state.query = query;
  go("results", { q: query });
}

function onScreenKeyboard(input, onChange) {
  const rows = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"];
  const type = (text) => {
    input.value += text;
    state.query = input.value;
    onChange();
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
        onclick: () => { input.value = input.value.slice(0, -1); state.query = input.value; onChange(); } }, "⌫"));
    }
    keyboard.append(line);
  });
  keyboard.append(el("div", { class: "krow" },
    el("button", { class: "key wide", type: "button", tabindex: "-1", onclick: () => type(" ") }, t("space")),
    el("button", { class: "key action", type: "button", tabindex: "-1",
                   onclick: () => runSearch(input.value) }, t("search"))));
  return keyboard;
}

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
  const n = data.results.length;
  main.replaceChildren(backButton(), heading,
    el("p", { class: "count", text: n === 1 ? t("oneObject") : t("objectsFound", { n }) }),
    el("ul", { class: "results" }, data.results.map((item) => el("li", {}, resultCard(item, data.query)))));
}

function resultCard(item, query) {
  return el("button", { class: "result", type: "button", onclick: () => go("item", { id: item.id }) },
    item.thumbnail ? el("img", { class: "thumb", src: item.thumbnail, alt: "" }) : el("span", { class: "thumb" }),
    el("span", {},
      el("span", { class: "title" }, markMatches(item.title, query)),
      el("span", { class: "meta" }, markMatches([item.creator, item.date_made].filter(Boolean).join(", "), query)),
      item.on_display
        ? el("span", { class: "meta", text: item.area_name + " · " + floorLabel(floorOf(item)) })
        : el("span", { class: "badge", text: t("notOnDisplay") })));
}
// The server sends English floor names; map back to the number so they can be translated.
function floorOf(item) {
  for (const [num, name] of Object.entries(FLOOR_LABELS.en)) if (name === item.floor_name) return num;
  return "";
}

async function renderItem(args, id) {
  showLoading();
  const item = await api("/api/items/" + args.id);
  if (!stillCurrent(id)) return;

  const images = item.media.filter((m) => m.kind === "image");
  const picture = images.length
    ? el("figure", { class: "hero-fig" },
        el("img", { class: "hero", src: images[0].url, alt: item.title }),
        images[0].caption ? el("figcaption", { class: "credit", text: images[0].caption }) : null)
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

async function renderDirections(args, id) {
  showLoading();
  const query = new URLSearchParams({ kiosk: state.kioskId, accessible: state.accessible ? "1" : "0" });
  if (args.item) query.set("item", args.item);
  if (args.area) query.set("area", args.area);
  const [result, plan] = await Promise.all([api("/api/directions?" + query.toString()), api("/api/areas")]);
  if (!stillCurrent(id)) return;

  const toggle = el("button", {
    class: "toggle", type: "button", "aria-pressed": String(state.accessible),
    onclick: () => { state.accessible = !state.accessible; go("directions", args, false); },
  }, el("span", { class: "box" }), t("stepFree"));

  if (!result.ok) {
    setScreen(backButton(),
      el("h2", { text: t("directionsTo") + " " + args.name }),
      el("p", { class: "notice", text: result.message }),
      result.reason === "no_route" ? toggle : null);
    return;
  }

  const byId = Object.fromEntries(plan.areas.map((a) => [a.id, a]));
  const geo = routeGeometry(result, byId);
  const total = result.steps.length;
  const last = total - 1;
  const photos = stepPhotos(result, byId);
  const multiFloor = geo.floors.length > 1;
  let active = state.stepMode ? 0 : null;
  let mapFloor = active === null ? geo.start.floor : stepFloor(geo, result, byId, active);

  const mapCard = el("section", { class: "map-card", "aria-label": t("routeMap") });
  const stepsArea = el("div", { class: "steps-area" });

  function drawMap() {
    const svg = drawFloor(plan.areas, plan.links, mapFloor, {
      kioskArea: result.area_ids[0], target: result.area_ids[result.area_ids.length - 1],
      routeIds: result.area_ids, route: geo, active, onFloor: (f) => { mapFloor = f; drawMap(); },
    });
    const scroller = el("div", { class: "plan-scroll" }, svg);
    const tabs = multiFloor
      ? el("div", { class: "tabs compact", role: "tablist" }, geo.floors.map((f) =>
          el("button", { class: "tab", type: "button", role: "tab", "aria-selected": String(f === mapFloor),
                         onclick: () => { mapFloor = f; drawMap(); } }, floorLabel(f))))
      : el("span", { class: "map-floor", text: floorLabel(mapFloor) });
    mapCard.replaceChildren();
    appendAll(mapCard, [
      el("div", { class: "map-head" },
        el("p", { class: "map-caption", text: active === null ? t("wholeRoute") : t("stepOf", { n: active + 1, total }) }),
        tabs),
      scroller,
      routeLegend(),
      active !== null && !state.stepMode
        ? el("button", { class: "btn secondary map-reset", type: "button", onclick: () => select(null) }, t("showWholeRoute"))
        : null]);
    centerOnX(scroller, focusX(geo, mapFloor, active));
  }

  function select(k, fromList) {
    active = k;
    mapFloor = k === null ? geo.start.floor : stepFloor(geo, result, byId, k);
    drawMap();
    if (state.stepMode) drawStepper();
    else markActive();
    const box = mapCard.getBoundingClientRect();
    if (fromList && k !== null && (box.bottom < 120 || box.top > window.innerHeight - 120)) {
      mapCard.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function markActive() {
    stepsArea.querySelectorAll(".route-step").forEach((button, i) =>
      button.setAttribute("aria-pressed", String(i === active)));
  }

  function stepFloorText(k) {
    const [first, end] = result.legs[k];
    const from = byId[result.area_ids[first]].floor, to = byId[result.area_ids[end]].floor;
    return from === to ? floorLabel(to) : floorChange(from, to);
  }

  // In the list, a photo repeated by the next step is shown once.
  function listPhoto(k) {
    const photo = photos[k], before = photos[k - 1];
    return photo && !(k !== last && before && before.url === photo.url) ? photo : null;
  }

  function drawList() {
    stepsArea.replaceChildren(
      el("p", { class: "small hint", text: t("tapStep") }),
      el("ol", { class: "route-steps" }, result.steps.map((text, k) =>
        el("li", { class: k === last ? "arrive" : null },
          el("button", { class: "route-step", type: "button", "aria-pressed": "false",
                         onclick: () => select(active === k ? null : k, true) },
            el("span", { class: "step-num", "aria-hidden": "true" }, k === last ? "" : String(k + 1)),
            el("span", { class: "step-main" },
              el("span", { class: "step-words", text }),
              multiFloor ? el("span", { class: "step-floor", text: stepFloorText(k) }) : null),
            listPhoto(k) ? el("img", { class: "step-photo", src: photos[k].url, alt: "", loading: "lazy" }) : null)))));
    markActive();
  }

  function drawStepper() {
    const k = active;
    stepsArea.replaceChildren(el("div", { class: "stepper" + (k === last ? " arrive" : "") },
      photos[k] ? el("img", { class: "stepper-photo", src: photos[k].url, alt: "" }) : null,
      el("p", { class: "step-count", text: t("stepOf", { n: k + 1, total }) }),
      el("div", { class: "step-dots", "aria-hidden": "true" },
        result.steps.map((_, i) => el("span", { class: i <= k ? "on" : null }))),
      el("p", { class: "step-text", text: result.steps[k] }),
      el("div", { class: "row" },
        el("button", { class: "btn secondary", type: "button", disabled: k === 0,
          onclick: () => select(k - 1) }, "← " + t("previous")),
        el("button", { class: "btn", type: "button", disabled: k === last,
          onclick: () => select(k + 1) }, t("next") + " →"))));
  }

  const modeButtons = [[false, t("allSteps")], [true, t("oneStep")]].map(([mode, label]) =>
    el("button", { class: "seg-btn", type: "button", "aria-pressed": String(state.stepMode === mode),
      onclick: () => {
        if (state.stepMode === mode) return;
        state.stepMode = mode;
        modeButtons.forEach((b, i) => b.setAttribute("aria-pressed", String((i === 1) === mode)));
        if (mode && active === null) active = 0;
        if (!mode) drawList();
        select(active);
      } }, label));

  if (state.stepMode) drawStepper(); else drawList();

  const credits = [...new Set(photos.filter(Boolean).map((p) => p.credit.replace(/^Photo:\s*/i, "")).filter(Boolean))];
  const spoken = result.steps.map((s, i) => "Step " + (i + 1) + ". " + s).join(" ");
  setScreen(backButton(),
    el("h2", { text: t("directionsTo") + " " + (args.name || result.to) }),
    el("p", { class: "small" },
      t("minutes", { n: result.minutes }) + " · " + floorLabel(floorFromName(result.to_floor)) +
      (result.uses_stairs ? " · " + t("usesStairs") : "")),
    el("div", { class: "row" }, toggle, speakButton(t("readAloud"), spoken, "btn secondary"),
      el("div", { class: "seg", role: "group" }, modeButtons)),
    el("div", { class: "dir-layout" }, mapCard,
      el("div", { class: "dir-steps" }, stepsArea,
        t("contentNote") ? el("p", { class: "small", text: t("contentNote") }) : null,
        credits.length ? el("p", { class: "credits", text: t("photoCredits") + " " + credits.join(" · ") }) : null)));
  drawMap();
}

// Photo for each step: the place the step takes you, or the object itself on arrival.
function stepPhotos(result, byId) {
  const ids = result.area_ids;
  const last = result.steps.length - 1;
  return result.legs.map(([, end], k) => {
    const area = byId[ids[end]];
    if (k === last && result.item_photo) return { url: result.item_photo, credit: result.item_photo_credit };
    return area && area.photo ? { url: area.photo, credit: area.photo_credit } : null;
  });
}

function floorFromName(name) {
  for (const [num, label] of Object.entries(FLOOR_LABELS.en)) if (label === name) return num;
  return "";
}

async function renderPlan(args, id) {
  showLoading();
  const data = await api("/api/areas");
  if (!stillCurrent(id)) return;
  const areas = data.areas;
  const kioskArea = state.kiosk ? state.kiosk.area_id : null;
  const selected = args.select || null;
  const selectedArea = areas.find((a) => a.id === selected);
  const floor = args.floor !== undefined ? args.floor
    : selectedArea ? selectedArea.floor
    : (areas.find((a) => a.id === kioskArea) || { floor: 1 }).floor;

  const floors = [...new Set(areas.map((a) => a.floor))].sort((a, b) => b - a);
  const tabs = el("div", { class: "tabs", role: "tablist" }, floors.map((f) =>
    el("button", { class: "tab", type: "button", role: "tab", "aria-selected": String(f === floor),
      onclick: () => go("plan", { floor: f, select: null }, false) }, floorLabel(f))));

  const panel = el("div", { class: "panel", "aria-live": "polite" }, el("p", { text: t("tapArea") }));
  const svg = drawFloor(areas, data.links, floor, {
    kioskArea, selected, onPick: (areaId) => go("plan", { floor, select: areaId }, false) });

  const scroller = el("div", { class: "plan-scroll" }, svg);
  main.replaceChildren(backButton(), el("h2", { text: t("floorPlan") }), tabs,
    el("div", { class: "plan-wrap" }, el("div", { class: "map-card" }, scroller, planLegend()), panel));
  const focus = selectedArea && selectedArea.floor === floor ? selectedArea
    : areas.find((a) => a.id === kioskArea && a.floor === floor);
  if (focus) centerOnX(scroller, focus.x + focus.w / 2);

  if (selected && selectedArea && selectedArea.floor === floor) {
    const info = await api("/api/areas/" + selected + "/items");
    if (!stillCurrent(id)) return;
    fillAreaPanel(panel, info);
  }
}

// ---- Floor plan drawing ----
// Areas sit on a 640x360 plan; the view adds a margin on the left for the street.
const VIEW = { x: -28, y: 0, w: 668, h: 360 };
const STREET = { area: "ENTRANCE", name: "Madison Avenue" };

const isElevator = (area) => area.id.startsWith("ELEVATOR_");

// Room name sits at the top of the room; routes and markers use the space below it.
function layoutOf(area) {
  const lines = isElevator(area) ? [] : wrapLabel(area.name.replace(/\s*\(.*\)$/, ""), area.w);
  const top = area.y + 19;
  const labelBottom = lines.length ? top + (lines.length - 1) * 14 + 6 : area.y;
  return { lines, top, labelBottom,
           anchor: { x: area.x + area.w / 2, y: Math.round((labelBottom + area.y + area.h) / 2) } };
}
function stairsSpot(area) { return { x: area.x + 24, y: area.y + 44 }; }

// Doorway between two rooms on the same floor: a point on each room's facing wall.
function doorBetween(a, b) {
  const y0 = Math.max(a.y, b.y), y1 = Math.min(a.y + a.h, b.y + b.h);
  const x0 = Math.max(a.x, b.x), x1 = Math.min(a.x + a.w, b.x + b.w);
  if (y1 - y0 >= 18 && (a.x + a.w <= b.x || b.x + b.w <= a.x)) {
    const clear = Math.max(layoutOf(a).labelBottom, layoutOf(b).labelBottom) + 10;
    const y = Math.min(Math.max((y0 + y1) / 2, clear), y1 - 10);
    const ax = a.x + a.w <= b.x ? a.x + a.w : a.x;
    const bx = a.x + a.w <= b.x ? b.x : b.x + b.w;
    return { a: { x: ax, y }, b: { x: bx, y }, side: "v" };
  }
  if (x1 - x0 >= 18 && (a.y + a.h <= b.y || b.y + b.h <= a.y)) {
    const x = (x0 + x1) / 2;
    const ay = a.y + a.h <= b.y ? a.y + a.h : a.y;
    const by = a.y + a.h <= b.y ? b.y : b.y + b.h;
    return { a: { x, y: ay }, b: { x, y: by }, side: "h" };
  }
  return null;
}

// Turns the route into line pieces per floor, plus step numbers and floor-change markers.
function routeGeometry(result, byId) {
  const ids = result.area_ids;
  const pieces = [], badges = [], changes = [];
  const anchorOf = (area) => layoutOf(area).anchor;
  let at = anchorOf(byId[ids[0]]);
  result.legs.forEach(([first, end], k) => {
    const fromFloor = byId[ids[first]].floor;
    const toFloor = byId[ids[end]].floor;
    for (let j = first; j < end; j++) {
      const a = byId[ids[j]], b = byId[ids[j + 1]];
      if (a.floor === b.floor) {
        const door = doorBetween(a, b);
        const points = door ? [at, door.a, door.b] : [at, anchorOf(b)];
        pieces.push({ floor: a.floor, step: k, points });
        at = points[points.length - 1];
      } else {
        const lift = isElevator(a) && isElevator(b);
        const via = lift ? anchorOf(a) : stairsSpot(a);
        pieces.push({ floor: a.floor, step: k, points: [at, via] });
        if (a.floor === fromFloor) changes.push({ floor: a.floor, step: k, at: via, to: toFloor, below: layoutOf(a).labelBottom });
        at = lift ? anchorOf(b) : stairsSpot(b);
        if (b.floor === toFloor) changes.push({ floor: b.floor, step: k, at, from: fromFloor });
      }
    }
    if (fromFloor === toFloor && end > first) badges.push({ floor: toFloor, step: k, at });
  });
  const start = byId[ids[0]];
  const target = byId[ids[ids.length - 1]];
  pieces.push({ floor: target.floor, step: result.legs.length - 1, points: [at, anchorOf(target)] });

  const floors = [start.floor];
  for (const piece of pieces) {
    if (pathLength(piece.points) > 1 && !floors.includes(piece.floor)) floors.push(piece.floor);
  }
  if (!floors.includes(target.floor)) floors.push(target.floor);
  return { pieces, badges, changes, floors,
           start: { floor: start.floor, at: anchorOf(start) }, end: { floor: target.floor, at: anchorOf(target) } };
}

function stepFloor(geo, result, byId, k) {
  const piece = geo.pieces.find((p) => p.step === k && pathLength(p.points) > 1);
  return piece ? piece.floor : byId[result.area_ids[result.legs[k][1]]].floor;
}

function focusX(geo, floor, active) {
  const points = geo.pieces.filter((p) => p.floor === floor && (active === null || p.step === active))
    .flatMap((p) => p.points);
  if (!points.length) return geo.start.floor === floor ? geo.start.at.x : null;
  return (Math.min(...points.map((p) => p.x)) + Math.max(...points.map((p) => p.x))) / 2;
}

function pathLength(points) {
  let total = 0;
  for (let i = 1; i < points.length; i++) total += Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y);
  return total;
}

// On narrow screens the plan scrolls sideways; keep the part that matters in view.
function centerOnX(scroller, x) {
  if (x === null || x === undefined || scroller.scrollWidth <= scroller.clientWidth) return;
  scroller.scrollLeft = (x - VIEW.x) / VIEW.w * scroller.scrollWidth - scroller.clientWidth / 2;
}

function drawFloor(areas, links, floor, opts) {
  const byId = Object.fromEntries(areas.map((a) => [a.id, a]));
  const here = areas.filter((a) => a.floor === floor);
  const routeIds = opts.routeIds || [];
  const svg = svgEl("svg", { class: "plan", viewBox: [VIEW.x, VIEW.y, VIEW.w, VIEW.h].join(" "),
    role: opts.onPick ? "group" : "img", "aria-label": t("mapOf", { floor: floorLabel(floor) }) },
    svgEl("defs", {},
      svgEl("pattern", { id: "closed-hatch", width: 8, height: 8, patternUnits: "userSpaceOnUse",
                         patternTransform: "rotate(45)" },
        svgEl("rect", { width: 8, height: 8, class: "hatch-bg" }),
        svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 8, class: "hatch-line" }))));

  const left = Math.min(...here.map((a) => a.x)) - 12, top = Math.min(...here.map((a) => a.y)) - 12;
  const right = Math.max(...here.map((a) => a.x + a.w)) + 12, bottom = Math.max(...here.map((a) => a.y + a.h)) + 12;
  svg.append(svgEl("rect", { class: "building", x: left, y: top, width: right - left, height: bottom - top, rx: 3 }));

  const entrance = here.find((a) => a.id === STREET.area);
  if (entrance) {
    const y = entrance.y + entrance.h / 2;
    svg.append(
      svgEl("text", { class: "street", x: left - 15, y, transform: `rotate(-90 ${left - 15} ${y})`, "text-anchor": "middle" }, STREET.name),
      svgEl("rect", { class: "door-gap", x: left - 4, y: y - 13, width: 8, height: 26 }),
      svgEl("path", { class: "entry-arrow", d: `M${left - 9} ${y} h${entrance.x - left + 4} m-6 -5 l6 5 l-6 5` }));
  }

  for (const area of here) {
    const classes = ["area", "kind-" + area.kind];
    if (!area.open) classes.push("closed");
    if (routeIds.includes(area.id)) classes.push("on-route");
    if (area.id === opts.selected || area.id === opts.target) classes.push("selected");
    const name = area.name + (area.open ? "" : ", " + t("closed"));
    const group = svgEl("g", { class: classes.join(" "), "aria-label": name },
      svgEl("rect", { x: area.x, y: area.y, width: area.w, height: area.h, rx: 2 }));
    if (opts.onPick) {
      setAttrs(group, { tabindex: "0", role: "button",
        onclick: () => opts.onPick(area.id),
        onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); opts.onPick(area.id); } } });
    }
    if (area.kind === "garden") {
      for (const [fx, fy, r] of [[0.13, 0.55, 9], [0.22, 0.84, 7], [0.86, 0.5, 8], [0.9, 0.83, 10], [0.62, 0.88, 6]]) {
        group.append(svgEl("circle", { class: "tree", cx: area.x + area.w * fx, cy: area.y + area.h * fy, r }));
      }
    }
    svg.append(group);
  }

  for (const [a, b] of links) {
    const ra = byId[a], rb = byId[b];
    if (!ra || !rb || ra.floor !== floor || rb.floor !== floor) continue;
    const door = doorBetween(ra, rb);
    if (!door) continue;
    for (const p of [door.a, door.b]) {
      svg.append(door.side === "v"
        ? svgEl("rect", { class: "door-gap", x: p.x - 2.5, y: p.y - 9, width: 5, height: 18 })
        : svgEl("rect", { class: "door-gap", x: p.x - 9, y: p.y - 2.5, width: 18, height: 5 }));
    }
  }

  const route = opts.route ? drawRoute(opts.route, floor, opts.active, opts.onFloor) : null;
  if (route) svg.append(route.lines);

  const stairsAreas = new Set(links.filter((l) => l[2]).flatMap((l) => [l[0], l[1]]));
  for (const area of here) {
    const anchor = layoutOf(area).anchor;
    if (isElevator(area)) svg.append(icon("elevator", anchor));
    else if (area.id === "RESTROOMS") svg.append(icon("restroom", anchor));
    else if (area.id === "SHOP") svg.append(icon("shop", anchor));
    if (stairsAreas.has(area.id)) svg.append(icon("stairs", stairsSpot(area)));
  }

  for (const area of here) {
    const { lines, top } = layoutOf(area);
    const label = svgEl("g", { class: "room-label kind-" + area.kind + (area.open ? "" : " closed"), "aria-hidden": "true" });
    lines.forEach((line, i) => label.append(
      svgEl("text", { x: area.x + area.w / 2, y: top + i * 14, "text-anchor": "middle" }, line)));
    if (!area.open) {
      label.append(svgEl("text", { class: "closed-label", x: area.x + area.w / 2,
        y: top + lines.length * 14, "text-anchor": "middle" }, t("closed")));
    }
    svg.append(label);
  }

  if (route) svg.append(route.marks);
  if (opts.route && opts.route.end.floor === floor) svg.append(destinationPin(opts.route.end.at));
  const kiosk = here.find((a) => a.id === opts.kioskArea);
  if (kiosk) {
    const at = layoutOf(kiosk).anchor;
    svg.append(svgEl("g", { class: "you-are-here", "aria-hidden": "true" },
      svgEl("circle", { class: "pulse", cx: at.x, cy: at.y, r: 13 }),
      svgEl("circle", { class: "dot", cx: at.x, cy: at.y, r: 7 }),
      pill(kiosk.x + 4, kiosk.y - 7, t("legendHere"), "here-pill")));
  }
  return svg;
}

function drawRoute(geo, floor, active, onFloor) {
  const layer = svgEl("g", { class: "route", "aria-hidden": "true" });
  const marks = svgEl("g", { class: "route-marks", "aria-hidden": "true" });
  const pieces = geo.pieces.filter((p) => p.floor === floor && pathLength(p.points) > 1);
  const lit = (p) => active === null || p.step === active;
  const points = (p) => p.points.map((q) => q.x + "," + q.y).join(" ");
  const line = (p, cls) => svgEl("polyline", { class: cls, points: points(p) });
  for (const p of pieces.filter((q) => !lit(q))) layer.append(line(p, "route-dim"));
  const on = pieces.filter(lit);
  for (const p of on) layer.append(line(p, "route-casing"));
  for (const p of on) layer.append(line(p, "route-line" + (active === null ? "" : " active")));
  for (const p of on) layer.append(line(p, "route-flow"));
  for (const p of on) {
    for (let i = 1; i < p.points.length; i++) {
      const a = p.points[i - 1], b = p.points[i];
      if (Math.hypot(b.x - a.x, b.y - a.y) < 34) continue;
      const angle = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
      layer.append(svgEl("path", { class: "chevron", d: "M-3.5 -4.5 L2 0 L-3.5 4.5",
        transform: `translate(${(a.x + b.x) / 2} ${(a.y + b.y) / 2}) rotate(${angle})` }));
    }
  }
  for (const c of geo.changes.filter((c) => c.floor === floor)) {
    if (c.to === undefined) continue;
    const dim = active !== null && c.step !== active ? " dim" : "";
    const above = c.at.y - 26 > c.below;
    const tag = pill(c.at.x + 15, above ? c.at.y - 16 : c.at.y + 18, floorChange(c.floor, c.to), "floor-pill" + dim);
    setAttrs(tag, { onclick: () => onFloor(c.to) });
    marks.append(tag);
  }
  for (const b of geo.badges.filter((b) => b.floor === floor)) {
    const dim = active !== null && b.step !== active ? " dim" : "";
    marks.append(svgEl("g", { class: "badge" + dim + (b.step === active ? " active" : "") },
      svgEl("circle", { cx: b.at.x, cy: b.at.y, r: 10 }),
      svgEl("text", { x: b.at.x, y: b.at.y + 3.6, "text-anchor": "middle" }, String(b.step + 1))));
  }
  return { lines: layer, marks };
}
function floorChange(from, to) { return (to > from ? "↑ " : "↓ ") + floorLabel(to); }

function destinationPin(at) {
  return svgEl("g", { class: "pin", "aria-hidden": "true" },
    svgEl("ellipse", { class: "pin-shadow", cx: at.x, cy: at.y, rx: 6, ry: 2.2 }),
    svgEl("path", { d: `M${at.x} ${at.y} c-2 -6 -10 -10 -10 -18 a10 10 0 1 1 20 0 c0 8 -8 12 -10 18 z` }),
    svgEl("circle", { class: "pin-hole", cx: at.x, cy: at.y - 18, r: 3.8 }));
}

function pill(x, y, text, cls) {
  const width = text.length * 6.3 + 14;
  const left = Math.min(x, VIEW.x + VIEW.w - width - 2);
  return svgEl("g", { class: "pill " + cls },
    svgEl("rect", { x: left, y: y - 9, width, height: 17, rx: 8.5 }),
    svgEl("text", { x: left + 7, y: y + 3 }, text));
}

function icon(kind, at) {
  const { x, y } = at;
  const g = svgEl("g", { class: "icon icon-" + kind, "aria-hidden": "true" },
    svgEl("rect", { x: x - 11, y: y - 11, width: 22, height: 22, rx: 5 }));
  if (kind === "elevator") {
    g.append(svgEl("path", { class: "glyph-fill", d: `M${x - 4.5} ${y - 2} L${x} ${y - 7.5} L${x + 4.5} ${y - 2} Z M${x - 4.5} ${y + 2} L${x} ${y + 7.5} L${x + 4.5} ${y + 2} Z` }));
  } else if (kind === "stairs") {
    g.append(svgEl("path", { class: "glyph", d: `M${x - 7} ${y + 6} h4 v-4 h4 v-4 h4 v-4 h3` }));
  } else if (kind === "restroom") {
    g.append(svgEl("text", { class: "glyph-text", x, y: y + 3.5, "text-anchor": "middle" }, "WC"));
  } else if (kind === "shop") {
    g.append(svgEl("path", { class: "glyph", d: `M${x - 5.5} ${y - 2} h11 l-1 8.5 h-9 z M${x - 3} ${y - 2} v-1.5 a3 3 0 0 1 6 0 v1.5` }));
  }
  return g;
}

function routeLegend() {
  return el("ul", { class: "legend compact", "aria-label": t("legend") },
    el("li", {}, el("span", { class: "swatch you" }), t("legendHere")),
    el("li", {}, el("span", { class: "swatch route" }), t("legendRoute")),
    el("li", {}, el("span", { class: "swatch badge-swatch", text: "1" }), t("legendStep")),
    el("li", {}, legendIcon(destinationPin({ x: 0, y: 11 }), "-11 -12 22 26"), t("legendDestination")));
}
function legendIcon(node, viewBox = "-11 -11 22 22") {
  return el("span", { class: "swatch-icon" }, svgEl("svg", { viewBox, width: 20, height: 20, "aria-hidden": "true" }, node));
}

function planLegend() {
  const entry = (cls, key) => el("li", {}, el("span", { class: "swatch " + cls }), t(key));
  return el("ul", { class: "legend", "aria-label": t("legend") },
    entry("you", "legendHere"),
    entry("kind-gallery", "legendGallery"),
    entry("kind-room", "legendRoom"),
    entry("kind-landmark", "legendLandmark"),
    entry("kind-service", "legendService"),
    entry("kind-garden", "legendGarden"),
    entry("closed", "closed"),
    el("li", {}, legendIcon(icon("elevator", { x: 0, y: 0 })), t("elevator")),
    el("li", {}, legendIcon(icon("stairs", { x: 0, y: 0 })), t("legendStairs")));
}

function wrapLabel(text, width) {
  const maxChars = Math.max(5, Math.floor((width - 8) / 6.4));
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
  panel.replaceChildren();
  appendAll(panel, [
    area.photo ? el("figure", { class: "panel-photo" },
      el("img", { src: area.photo, alt: area.name }),
      area.photo_credit ? el("figcaption", { class: "credit", text: area.photo_credit }) : null) : null,
    el("h3", { text: area.name }), el("p", { class: "small", text: floorLabel(floorFromName(area.floor_name)) })]);
  if (!area.open) panel.append(el("p", { class: "notice", text: area.closed_text }));
  if (items.length) {
    panel.append(el("p", { text: t("inArea") }),
      el("ul", {}, items.map((item) => el("li", {},
        el("button", { type: "button", onclick: () => go("item", { id: item.id }) },
          item.thumbnail ? el("img", { class: "mini", src: item.thumbnail, alt: "" }) : null,
          el("span", {}, item.title, item.on_display ? null : " (" + t("notOnDisplay") + ")"))))));
  } else {
    panel.append(el("p", { class: "small", text: t("nothingHere") }));
  }
  if (area.open && (!state.kiosk || state.kiosk.area_id !== area.id)) {
    panel.append(el("button", { class: "btn", type: "button",
      onclick: () => go("directions", { area: area.id, name: area.name }) }, t("directionsHere")));
  }
}

let speakingButton = null;
function speakButton(label, text, className) {
  const button = el("button", { class: className, type: "button" }, "♪ " + label);
  if (!("speechSynthesis" in window)) { button.disabled = true; return button; }
  button.addEventListener("click", () => {
    if (speakingButton === button) { stopSpeaking(); return; }
    stopSpeaking();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-US";  // descriptions are English-only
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
  measureTopbar();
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

let idleTimer = null;
let idleCountdown = null;
let idleOverlay = null;
function isFreshHome() {
  const root = document.documentElement.classList;
  return state.current && state.current.name === "home" && !state.history.length && !state.query &&
    state.lang === "en" && !root.contains("large") && !root.contains("contrast");
}
function resetIdleTimer() {
  clearTimeout(idleTimer);
  hideIdleWarning();
  idleTimer = setTimeout(() => {
    if (isFreshHome()) { resetIdleTimer(); return; }
    showIdleWarning();
  }, (IDLE_SECONDS - WARN_SECONDS) * 1000);
}
function showIdleWarning() {
  let left = WARN_SECONDS;
  const body = el("p", { text: t("idleBody", { n: left }) });
  const keep = el("button", { class: "btn", type: "button", onclick: resetIdleTimer }, t("keepBrowsing"));
  idleOverlay = el("div", { class: "idle-overlay" },
    el("div", { class: "idle-card", role: "alertdialog", "aria-modal": "true", "aria-labelledby": "idle-title" },
      el("h2", { id: "idle-title", text: t("stillThere") }),
      el("p", { class: "idle-num", "aria-hidden": "true", text: String(left) }),
      body, keep));
  document.body.append(idleOverlay);
  keep.focus();
  idleCountdown = setInterval(() => {
    left -= 1;
    if (left <= 0) { startOver(true); resetIdleTimer(); return; }
    idleOverlay.querySelector(".idle-num").textContent = String(left);
    body.textContent = t("idleBody", { n: left });
  }, 1000);
}
function hideIdleWarning() {
  clearInterval(idleCountdown);
  if (idleOverlay) { idleOverlay.remove(); idleOverlay = null; }
}
["pointerdown", "keydown", "input", "touchstart"].forEach((name) =>
  document.addEventListener(name, resetIdleTimer, { passive: true }));

// The directions map sticks just below the top bar.
const topbar = document.querySelector(".topbar");
function measureTopbar() {
  if (topbar) document.documentElement.style.setProperty("--topbar-h", topbar.offsetHeight + "px");
}
window.addEventListener("resize", measureTopbar);

async function init() {
  measureTopbar();
  try {
    const data = await api("/api/kiosks");
    const kiosk = data.kiosks.find((k) => k.id === state.kioskId) || data.kiosks[0];
    if (kiosk) {
      state.kioskId = kiosk.id;
      const areas = await api("/api/areas");
      const area = areas.areas.find((a) => a.id === kiosk.area_id);
      state.kiosk = { ...kiosk, area_name: area ? area.name : "" };
    }
    const staffLink = document.getElementById("staff-link");
    staffLink.href = staffLink.getAttribute("href") + "?kiosk=" + encodeURIComponent(state.kioskId);
  } catch (err) {
    console.error(err);
  }
  setLanguage("en");
  startOver(true);
  resetIdleTimer();
}
init();
