// GitHub Pages cannot run Python, so this runs the same museum backend inside the browser
// with Pyodide. Calls to /api/... are answered here instead of by a server. Each visitor gets
// their own copy of the database, saved in the browser (IndexedDB).
"use strict";
(() => {
  const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
  const DATA_DIR = "/museum-data";
  const realFetch = window.fetch.bind(window);
  let token = null;
  let saving = Promise.resolve();

  const overlay = document.createElement("div");
  overlay.setAttribute("role", "status");
  overlay.style.cssText = "position:fixed;inset:0;z-index:100;display:flex;align-items:center;" +
    "justify-content:center;padding:2rem;text-align:center;background:#f6f2eb;color:#1c1815;" +
    "font:500 1.1rem/1.5 system-ui,sans-serif";
  overlay.textContent = "Starting the museum system… (the first visit takes a few seconds)";
  document.body.append(overlay);

  // Museum hours follow New York time, wherever the visitor is.
  globalThis.museumNow = () => {
    const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", {
      timeZone: "America/New_York", year: "numeric", month: "numeric", day: "numeric",
      hour: "numeric", minute: "numeric", hourCycle: "h23",
    }).formatToParts(new Date()).map((p) => [p.type, p.value]));
    return [parts.year, parts.month, parts.day, parts.hour % 24, parts.minute].join(",");
  };

  const BOOT = `
import json, os, sys
from datetime import datetime
from urllib.parse import parse_qs
sys.path.insert(0, "/home/pyodide")
import js
from museum import auth, server
from museum.database import Database

auth.HASH_ROUNDS = 2000
server.media_url = lambda file: "static/media/" + file if file else None

# Empty stand-ins, so "is this picture in frontend/media?" checks see the site's pictures.
os.makedirs(server.MEDIA_DIR, exist_ok=True)
for _name in media_files:
    open(os.path.join(server.MEDIA_DIR, _name), "a").close()

def _now():
    y, m, d, hh, mm = (int(x) for x in js.museumNow().split(","))
    return datetime(y, m, d, hh, mm)

_db = Database("${DATA_DIR}/museum.db")
_db.create()
_app = server.MuseumApp(_db, clock=_now, demo_login=True)

def handle(method, path, query, body, token):
    try:
        data = json.loads(body) if body else {}
        if not isinstance(data, dict):
            raise server.ApiError(400, "Request body must be a JSON object.")
        result = _app.handle(method, path, parse_qs(query), data, token or None, "127.0.0.1")
        status, payload = result[0], result[1]
        cookie = result[2].get("Set-Cookie", "") if len(result) > 2 else ""
    except server.ApiError as e:
        status, payload, cookie = e.status, {"error": e.message}, ""
    except ValueError:
        status, payload, cookie = 400, {"error": "Request body must be JSON."}, ""
    return json.dumps([status, payload, cookie])
`;

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = src;
      script.onload = resolve;
      script.onerror = () => reject(new Error("Could not load " + src));
      document.head.append(script);
    });
  }

  function syncFiles(pyodide, load) {
    return new Promise((resolve) => pyodide.FS.syncfs(load, (err) => {
      if (err) console.error("Could not sync saved data", err);
      resolve();
    }));
  }

  const ready = (async () => {
    await loadScript(PYODIDE + "pyodide.js");
    const pyodide = await loadPyodide({ indexURL: PYODIDE });
    await pyodide.loadPackagesFromImports("import sqlite3");
    const bundle = await (await realFetch("static/py/museum.json", { cache: "no-store" })).json();
    pyodide.FS.mkdirTree("/home/pyodide/museum");
    for (const [name, text] of Object.entries(bundle.package)) pyodide.FS.writeFile("/home/pyodide/museum/" + name, text);
    pyodide.globals.set("media_files", pyodide.toPy(bundle.media));
    pyodide.FS.mkdirTree(DATA_DIR);
    pyodide.FS.mount(pyodide.FS.filesystems.IDBFS, {}, DATA_DIR);
    await syncFiles(pyodide, true);
    pyodide.runPython(BOOT);
    await syncFiles(pyodide, false);
    overlay.remove();
    return { pyodide, handle: pyodide.globals.get("handle") };
  })();

  ready.catch((err) => {
    console.error(err);
    overlay.textContent = "Sorry, the demo could not start. Check your internet connection and reload the page.";
  });

  window.fetch = async (input, options = {}) => {
    const url = new URL(typeof input === "string" ? input : input.url, window.location.href);
    if (url.origin !== window.location.origin || !url.pathname.startsWith("/api/")) {
      return realFetch(input, options);
    }
    const { pyodide, handle } = await ready;
    const method = (options.method || "GET").toUpperCase();
    const [status, payload, cookie] = JSON.parse(
      handle(method, url.pathname, url.search.slice(1), options.body || "", token || ""));
    if (cookie) {
      const match = cookie.match(/^staff_session=([^;]*)/);
      token = match && match[1] ? match[1] : null;
    }
    if (method !== "GET") {
      saving = saving.then(() => syncFiles(pyodide, false));
      await saving;
    }
    return new Response(JSON.stringify(payload), { status, headers: { "Content-Type": "application/json" } });
  };
})();
