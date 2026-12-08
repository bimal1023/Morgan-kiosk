# Step (e) — Debugging Log

This log records the problems we found while building and testing the prototype,
how we found each one, the cause, and the fix. Add a new row each time you find
and fix a bug (copy the template at the bottom).

## Bugs found and fixed

### Bug 1 — "You are here" marker covered the room name
- **Found by:** manual test of the floor plan in the browser (screenshot).
- **What happened:** on Kiosk 1 the red "You are here" dot and label were drawn *inside*
  the Madison Avenue Entrance box, on top of the words "Madison Avenue Entrance".
  The entrance box is small, so the two texts overlapped and were hard to read.
- **Cause:** the marker was placed at a fixed position inside the top-left corner of the room box
  (`area.y + 14`), which only works for large rooms.
- **Fix:** draw the marker just **above** the room box (`area.y - 10`) in `frontend/js/kiosk.js`
  (`drawPlan` function). Checked again in English and Spanish — no overlap.

### Bug 2 — Server test crashed: "URL can't contain control characters"
- **Found by:** automated test `T-W13` (first run: 58 passed, 1 error).
- **What happened:** the test searched for `"test letter"` by putting the raw text into
  the URL: `/api/search?q=test letter`. Python's `urllib` refused to send a URL containing a space.
- **Cause:** a bug in the **test**, not in the program. A browser encodes the space
  automatically, and our kiosk uses `encodeURIComponent`, so real visitors were not affected.
- **Fix:** encode the space in the test (`q=test%20letter`). All 59 tests pass.
- **Lesson:** test code needs checking too; a failing test can be the test's fault.

### Bug 3 — Two elevator rides gave a confusing extra step
- **Found by:** code review of `directions.py` (the comment promised something the code did not do).
- **What happened:** going from the Upper Floor to the Lower Level by elevator produced
  two steps: "Take the glass elevator down to the Ground Floor." followed by
  "Take the glass elevator down to the Lower Level." A visitor might get out on the Ground Floor.
- **Cause:** each walkway between elevator stops was turned into its own step.
- **Fix:** in `route_to_steps`, when an elevator ride follows another elevator ride, replace the
  previous step with the new one. Added test `T-D4` so this cannot come back.

### Bug 4 — Opening hours lost after saving to the database (prevented)
- **Found by:** checking the design before testing.
- **What could happen:** the Garden's hours are saved as JSON. JSON turns the weekday number `4`
  into the text `"4"`. The hours code looks up `table.get(4)` (a number), finds nothing, and
  would have shown the Garden as **always closed**.
- **Fix:** when reading an area from the database, turn the keys back into numbers
  (`_area_from_row` in `database.py`). Test `T-B2` checks it.

### Bug 5 — Idle timer had two branches doing the same thing (clean-up)
- **Found by:** code review of `kiosk.js`.
- **What happened:** the 60-second idle reset had an `if/else` where both branches called
  `startOver(true)` — no wrong behaviour, but confusing code.
- **Fix:** replaced it with a single call. Checked with manual test M10.

## Debugging techniques we used

1. **Run the tests after every change** (`python3 -m unittest discover -s backend/tests -t backend -v`).
2. **Read the traceback from the bottom up**: the last line says what went wrong, the lines
   above show which line of our code caused it.
3. **Breakpoints in VS Code**: click left of a line number to add a red dot, then start
   *Run and Debug → "Run kiosk server"*. When a kiosk request reaches that line the program
   pauses and you can look at every variable (for example `route` in `shortest_route`).
4. **Browser developer tools** (Right-click → Inspect → Console / Network) to see
   JavaScript errors and the JSON each request returns.
5. **Fixed test dates** (`clock=lambda: FRIDAY_NOON`) so time-based bugs can be repeated.
6. **Add a test for every bug fixed** (regression test) so it cannot come back unnoticed.

## Template for new bugs

```
### Bug N — short title
- Found by: (which test / who / how)
- What happened:
- Cause:
- Fix: (file and function)
- Test added:
```
