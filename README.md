# Morgan Library & Museum — Visitor Information Kiosk (Prototype)

COM 230 Group Project · Programming Part · Bimal & Deewash

A "walk up and use" kiosk that helps visitors **find items**, **learn about them**
(pictures, audio, video), and **get simple directions using landmarks**, plus a
**staff screen** for adding and changing exhibits.

Built with **Python only (standard library)** — nothing to install.
It follows our design from Week 9: a **three-tier, thin-client** system.

```
 Tier 1: Kiosk screen (browser)     Tier 2: Museum System (Python)      Tier 3: Database (SQLite)
 frontend/kiosk.html           -->  backend/museum/server.py        -->  backend/data/museum.db
 frontend/staff.html                backend/museum/search.py              backend/museum/database.py
                                    backend/museum/directions.py          backend/museum/seed_data.py
                                    backend/museum/hours.py
                                    backend/museum/auth.py
```

## Folder layout

```
Morgan-Kiosk/
├── backend/
│   ├── run.py              start the server
│   ├── museum/             Python package: server, API, database, search, directions, hours
│   ├── tests/              unit and end-to-end tests
│   └── data/               museum.db (created on first run, not in git)
├── frontend/
│   ├── kiosk.html          visitor kiosk
│   ├── staff.html          staff content manager
│   ├── css/                kiosk.css, staff.css
│   ├── js/                 kiosk.js, staff.js
│   └── media/              exhibit pictures, audio, video
└── docs/                   algorithms, pseudocode, testing, debugging log
```

The backend serves everything in `frontend/` under the `/static/` URL.

## How to run it in VS Code

1. Open VS Code → **File → Open Folder…** → choose the `Morgan-Kiosk` folder.
2. Open the terminal: **Terminal → New Terminal**.
3. Start the server:
   ```
   python3 backend/run.py
   ```
4. Open in your browser:
   - Visitor kiosk: <http://127.0.0.1:8000/?kiosk=KIOSK_1>
     (try `KIOSK_2` = Gilbert Court and `KIOSK_3` = Upper Floor Lobby)
   - Staff screen: <http://127.0.0.1:8000/staff>
     (demo login: see `DEMO_STAFF_USERNAME` / `DEMO_STAFF_PASSWORD` in `backend/museum/seed_data.py`)
5. Stop the server with **Ctrl + C**.

Other options:

| Command | What it does |
|---------|--------------|
| `python3 backend/run.py --reset` | Delete the database and reload the sample data |
| `python3 backend/run.py --port 8080` | Use a different port |
| `python3 backend/run.py --host 0.0.0.0` | Let phones, tablets and other computers on the same Wi-Fi connect (open `http://<this computer's IP>:8000`) |
| `python3 -m unittest discover -s backend/tests -t backend -v` | Run all 59 tests |

You can also use **Run and Debug** (left sidebar) → *Run kiosk server* / *Run all tests*.

## Screens and devices

- **Kiosk:** search with live suggestions and highlighted matches, item pages, landmark directions
  (all steps or one step at a time), a floor plan with a key, and an "Are you still there?" countdown
  before it resets for the next visitor.
- **Staff screen:** log in, then add, edit, move, or remove items and their media.
- **Any screen size:** both screens adapt to phones, tablets, the kiosk display, and large screens.
  On phones the on-screen keyboard is hidden (the phone's own keyboard is used), the floor plan
  scrolls sideways, and the staff list shows each item as a card.

## What is in the project

| Path | What it is | Owner |
|------|------------|-------|
| `docs/1_algorithms.md` | **(a)** Algorithms in plain steps | both |
| `docs/2_pseudocode.md` | **(b)** Pseudocode | both |
| `backend/museum/`, `frontend/` | **(c)** The code | see table above |
| `backend/tests/`, `docs/3_testing.md` | **(d)** Tests and results | both |
| `docs/4_debugging_log.md` | **(e)** Bugs found and fixed | both |
| `backend/museum/seed_data.py` | Sample rooms, walkways, kiosks, items | Deewash |
| `backend/museum/search.py` | Search + floor-plan look-up | Bimal |
| `backend/museum/directions.py` | Dijkstra shortest route + landmark steps | Deewash |
| `backend/museum/hours.py` | Garden hours, holidays, "opens Friday at 11 am" | Deewash |
| `backend/museum/server.py` | Web server and API | shared |
| `backend/museum/database.py` | SQLite database | shared |
| `frontend/kiosk.html`, `css/kiosk.css`, `js/kiosk.js` | Kiosk screen | Bimal |
| `frontend/staff.html`, `css/staff.css`, `js/staff.js` | Staff content manager | shared |

## Requirements covered

| Requirement | Where |
|-------------|-------|
| UR-F1 / SR-F1 search by name, artist, exhibition | `search.py`, `/api/search`; live suggestions on the kiosk |
| UR-F2 touch floor plan to see items | floor plan screen with a key, `/api/areas/<id>/items` |
| UR-F3 / SR-F4 pictures, audio, video | item screen; images, MP3, MP4 |
| UR-F4 / SR-F3 / DR-F3 landmark directions | `directions.py`, `/api/directions` |
| UR-F5, UR-F6, SR-F5 staff add/change/remove/move items | staff screen, `/api/staff/...` |
| SR-F6 reset after 60 s | `kiosk.js` idle timer, with a 10 s "Are you still there?" warning |
| UR-NF2 accessibility | larger text, high contrast, read aloud, step-free route, one-step-at-a-time directions, 56 px+ buttons |
| UR-NF3 languages | English / Español interface |
| SR-NF1, SR-NF2 speed, 20 kiosks | threaded server; test T-W10 |
| SR-NF3 runs in a browser | thin client, no install; adapts to phones, tablets, and large displays |
| SR-NF4 only staff change content, no visitor data stored | login + session cookie; kiosks store nothing |
| DR-F1 catalogue fields | accession no., title, creator, date, materials |
| DR-F2 not on display → no directions | `plan_directions` |
| DR-F4 media only with permission | `permission` flag on media |
| DR-F5 closed areas | `hours.py`, hatched on floor plan |

## Adding real pictures, audio, and video

1. Copy the file (JPG/PNG/SVG, MP3, or MP4) into `frontend/media/`.
2. Staff screen → **Edit** the item → *Pictures, audio, and video* → enter the file name.
3. Tick **Permission** only if the museum has copyright or lender permission.

## Known limits (ideas for the next prototype)

These fit our Evolutionary Prototyping model — each version improves on the last.

- The floor plan and object data are **sample data** and must be checked with Visitor Services and curators.
- Object descriptions and directions are in English only; the Spanish option translates the buttons and headings.
- Staff add media by file name; a file-upload button would be easier.
- Changes are not yet reviewed/approved by a second person before going live.
- One demo staff account; real use needs individual accounts and a stronger password.
- Use HTTPS when running on the museum network.
- The fonts load from Google Fonts, so they need internet; offline, the screens fall back to the computer's built-in fonts.
