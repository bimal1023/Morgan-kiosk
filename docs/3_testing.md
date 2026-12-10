# Step (d) — Testing the Program

We tested in two ways:

1. **Automated tests**: 65 tests written with Python's built-in `unittest`.
   They run in about 1.5 seconds.
2. **Manual tests**: a person uses the kiosk and staff screens in a web browser
   and follows the checklist below.

## How to run the automated tests

In the VS Code terminal, from the `morgan-kiosk` folder:

```
python3 -m unittest discover -s backend/tests -t backend -v
```

Or in VS Code: **Run and Debug → "Run all tests"**, or open the **Testing** panel (the flask icon).

The tests use **fixed dates** (for example, Friday 27 November 2026 at noon) so the Garden
tests give the same answer whatever day they are run. The server tests start a real
server on a free port with a temporary database, so they never change `data/museum.db`.

## Automated test results

Last run: **65 tests, 65 passed, 0 failed** (10 December 2026, Python 3.9.6, macOS).

### Search — `backend/tests/test_search.py` (Bimal)

| ID | What is tested | Input | Expected result | Result |
|----|----------------|-------|-----------------|--------|
| T-S1 | Search by name (UR-F1) | "Gutenberg Bible" | Gutenberg Bible first | Pass |
| T-S2 | Search by artist | "mozart" | Haffner Symphony | Pass |
| T-S3 | Search by exhibition | "drawings and prints" | Book of Hours, The Three Trees | Pass |
| T-S4 | Capitals and punctuation ignored | "  CHRISTMAS-carol!! " | A Christmas Carol | Pass |
| T-S5 | Partial word while typing | "gut" | Gutenberg Bible | Pass |
| T-S6 | Small spelling mistake | "guttenberg" | Gutenberg Bible | Pass |
| T-S7 | Every word must match | "mozart bible" | no results | Pass |
| T-S8 | Stop words ignored | "the bible" | Gutenberg Bible | Pass |
| T-S9 | Empty search | "" and "   !!  " | no results | Pass |
| T-S10 | No match | "dinosaur" | no results | Pass |
| T-S11 | Not-on-display listed last (DR-F2) | "drawings" | Book of Hours last | Pass |
| T-S12 | Title match beats description match | "gutenberg" | Bible above a letter that mentions it | Pass |
| T-S13 | Items in a floor-plan area (UR-F2) | ENGELHARD, RESTROOMS | 2 items / none | Pass |

### Directions and opening hours — `backend/tests/test_directions.py` (Deewash)

| ID | What is tested | Input | Expected result | Result |
|----|----------------|-------|-----------------|--------|
| T-D1 | Landmark directions (UR-F4, DR-F3) | Entrance → East Room | via Gilbert Court, Passage, Rotunda; 60 m; ends with item and spot | Pass |
| T-D2 | Shortest route may use stairs | Entrance → Thaw Gallery | uses the staircase | Pass |
| T-D3 | Step-free route (UR-NF2) | same, step-free on | uses the glass elevator, no stairs | Pass |
| T-D4 | Two elevator rides joined | Upper Lobby → Restrooms, step-free | one step: "down to the Lower Level" | Pass |
| T-D5 | Already there | Gilbert Court → Gilbert Court | 1 step: "You have arrived" | Pass |
| T-D6 | Not on display (DR-F2) | Book of Hours | no directions, shows loan note | Pass |
| T-D7 | Garden closed (DR-F5) | Wednesday 12:00 | closed, "opens on Friday at 11 am" | Pass |
| T-D8 | Garden open | Friday 12:00 | directions given | Pass |
| T-D9 | Garden closed in the evening | Saturday 18:00 | closed, "opens tomorrow at 11 am" | Pass |
| T-D10 | Unknown place | target "NOWHERE" | friendly error | Pass |
| T-D11 | Whole map is connected | every kiosk → every area, with and without stairs | always a route | Pass |
| T-D12 | Every walkway works both ways | all paths | each A→B has B→A | Pass |
| T-D13 | Dijkstra picks the shorter route | small test graph | route via C | Pass |
| T-D14 | More steps can be shorter | A→D 100 m vs 3 × 5 m | 3-step route | Pass |
| T-D15 | No route | goal not connected | NoRouteError | Pass |
| T-D16 | Closed area is not walked through | X closed | route goes round X | Pass |
| T-D17 | No step-free route message | only stairs between floors | "step-free" message | Pass |
| T-D18 | Each step knows its part of the route (for the map) | Upper Floor Lobby → Restrooms, step-free | one leg per step; the two elevator rides share one leg | Pass |
| T-H1 | Thanksgiving date | 2026, 2027 | 26 Nov 2026, 25 Nov 2027 | Pass |
| T-H2 | Museum closed days | Monday, Thanksgiving, Christmas | closed | Pass |
| T-H3 | Christmas Eve early close | 24 Dec 2026 | 10:30–16:00 | Pass |
| T-H4 | Friday late opening | 27 Nov 2026 | 10:30–20:00 | Pass |
| T-H5 | Boundary times (opening and closing minute) | Garden, Fri 10:59 / 11:00 / 19:59 / 20:00 | closed / open / open / closed | Pass |
| T-H6 | Area without own hours | any area | open | Pass |
| T-H7 | Time format | 11:00, 10:30, 20:00, 12:00, 00:15 | 11 am, 10:30 am, 8 pm, 12 pm, 12:15 am | Pass |
| T-H8 | Opens later today | Garden, Friday 09:00 | "It opens today at 11 am." | Pass |

### Whole system — `backend/tests/test_server.py` (shared)

| ID | What is tested | Expected result | Result |
|----|----------------|-----------------|--------|
| T-W1 | Kiosk page loads in a browser (SR-NF3) | 200, page contains "Visitor Guide" | Pass |
| T-W2 | `searchItem` over the network (SR-F1) | "dickens" → A Christmas Carol in Morgan Stanley Gallery | Pass |
| T-W3 | `getDirections` over the network (SR-F3) | Gutenberg Bible → East Room | Pass |
| T-W4 | Directions depend on the kiosk | Kiosk 1 and Kiosk 3 give different steps | Pass |
| T-W5 | Bad requests | unknown kiosk / no target / "abc" → 400; missing item → 404 | Pass |
| T-W6 | Floor plan area items (UR-F2) | East Room → Gutenberg Bible, Lindau Gospels | Pass |
| T-W7 | Media without permission hidden (DR-F4) | Thoreau journal has no image shown | Pass |
| T-W8 | Garden hours shown on the floor plan | Friday: "Open today 11 am - 8 pm" | Pass |
| T-W9 | Path traversal blocked (security) | `/static/../backend/museum/auth.py` etc. → 404 | Pass |
| T-W10 | 20 kiosks at once (SR-NF1, SR-NF2) | 20 parallel search + directions, all under 2 s | Pass |
| T-W11 | Staff pages need login (SR-NF4) | 401 without login or with a fake cookie | Pass |
| T-W12 | Wrong password | 401, no cookie | Pass |
| T-W13 | Add → move → delete an item (UR-F5, UR-F6, SR-F5) | new item searchable at once; directions follow the move; gone after delete | Pass |
| T-W14 | Staff input checked | empty title / bad location / duplicate accession number → 400 | Pass |
| T-W15 | Media rules (SR-F4) | .wav refused, "../x.png" refused, missing file refused | Pass |
| T-W16 | Logout | session no longer works | Pass |
| T-W17 | Room photos and doorways for the map | East Room has its photo and credit; East Room–Rotunda link listed; photo file is served | Pass |
| T-W18 | Directions include the object's photo | Gutenberg Bible → its photo and credit | Pass |
| T-W19 | Demo login is off unless asked for (SR-NF4) | `/api/staff/demo-login` → 404 | Pass |
| T-W20 | Demo login (`--demo-login`) works only on the server's own computer | logged in as staff from 127.0.0.1; another address → 404 | Pass |
| T-B1 | Sample data loaded (SR-F2, DR-F1) | all items, paths, catalogue fields present | Pass |
| T-B2 | Opening-hours days stored correctly | Garden hours read back with number keys | Pass |
| T-B3 | Starting twice does not duplicate data | same number of items | Pass |
| T-B4 | Deleting an item deletes its media | no media left | Pass |
| T-B5 | Password not stored as plain text | password not found in database row | Pass |
| T-B6 | Database from an older version is upgraded | photo columns added, placeholder pictures swapped for photos | Pass |

---

## Manual test checklist (for "swap and test each other's work", Tue Dec 1)

Start the server (`python3 backend/run.py`) and open `http://127.0.0.1:8000/?kiosk=KIOSK_1`.
Write **Pass / Fail** and take a screenshot for the report.

| ID | Steps | Expected | Pass/Fail |
|----|-------|----------|-----------|
| M1 | Type "gut" with the on-screen keyboard, press Search | Gutenberg Bible appears with picture and location | |
| M2 | Open the Gutenberg Bible, press "Listen" | description is read aloud; button changes to "Stop" | |
| M3 | Press "Show me the way" | 5 numbered steps mentioning Gilbert Court and the Rotunda | |
| M4 | Turn on "Step-free route" for Mozart's Haffner Symphony | route uses the glass elevator | |
| M5 | Press "See the route on the floor plan" | route rooms outlined in gold, East Room selected | |
| M6 | Floor plan → touch the Garden on a Monday–Thursday | hatched "Closed" and "opens on Friday at 11 am" | |
| M7 | Search "Book of Hours" and open it | "Not on display" notice, no "Show me the way" button | |
| M8 | Press "Español" | buttons and headings change to Spanish | |
| M9 | Press "Larger text" and "High contrast" | text bigger; black/yellow/white colours | |
| M10 | Leave the kiosk alone for 60 seconds | returns to the home screen in English, search cleared | |
| M11 | Open `?kiosk=KIOSK_3` and ask for the East Room | directions start at the Upper Floor Lobby | |
| M12 | Open `/staff`, log in, edit an item's location, save | open the kiosk: the item shows the new room and route | |
| M13 | Staff: add a new item, then search for it on the kiosk | it appears straight away | |
| M14 | Staff: delete the new item | it disappears from kiosk search | |
| M15 | Open the kiosk on a phone or tablet (run with `--host 0.0.0.0`) | layout fits the smaller screen | |
