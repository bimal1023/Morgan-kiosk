# Step (a) — Algorithms

Museum Information System — The Morgan Library & Museum
COM 230 Group Project · Programming Part

An algorithm is a list of steps that solves one problem. Our system has six main
algorithms. Each one is linked to the requirements in our formal specification
(UR = user, SR = system, DR = domain requirement).

| # | Algorithm | Requirement(s) | Owner | Code |
|---|-----------|----------------|-------|------|
| A1 | Search for an item | UR-F1, SR-F1 | Bimal | `backend/museum/search.py` |
| A2 | Show items in a floor-plan area | UR-F2 | Bimal | `backend/museum/search.py` |
| A3 | Check opening hours | DR-F5 | Deewash | `backend/museum/hours.py` |
| A4 | Find the shortest route (Dijkstra) | SR-F3, UR-NF2 | Deewash | `backend/museum/directions.py` |
| A5 | Give landmark directions | UR-F4, DR-F2, DR-F3 | Deewash | `backend/museum/directions.py` |
| A6 | Staff update an item | UR-F5, UR-F6, SR-F5, SR-NF4 | Shared | `backend/museum/server.py`, `backend/museum/database.py` |
| A7 | Idle reset of the kiosk | SR-F6 | Bimal | `frontend/js/kiosk.js` |

---

## A1. Search for an item (searchItem)

**Input:** the words the visitor typed. **Output:** a list of matching items, best match first.

1. Change the search text to lower case and replace punctuation with spaces.
2. Split it into words. Remove small "stop words" such as *the, a, of, by*
   (unless the visitor typed only stop words).
3. If no words are left, return an empty list.
4. For each item in the database:
   1. Set the item's score to 0.
   2. For each search word, find the best match in the item's fields:
      - whole word match = 2 × field weight
      - start of a word ("gut" → "Gutenberg") = 1 × field weight
      - small spelling mistake (80% similar, e.g. "guttenberg") = 1 × field weight
      - Field weights: title 5, creator 4, exhibition 3, accession number 3, materials 1, description 1.
   3. If any search word matches nothing, the item does not match (score 0).
   4. Otherwise add up the points. Add 10 bonus points if the whole search appears in the title.
5. Keep items with a score above 0.
6. Sort by score (highest first). When scores are equal, put items on display before
   items not on display, then sort by title A–Z.
7. Return the first 20 items.

## A2. Show items in a floor-plan area

**Input:** the area the visitor touched. **Output:** the items in that area.

1. Go through every item and keep those whose location is the touched area.
2. Sort: items on display first, then by title A–Z.
3. If the area is closed now (A3), also return a "closed" message and the next opening time.
4. If the list is empty, the kiosk shows "There are no listed objects in this area."

## A3. Check opening hours

**Input:** an area and the current date and time. **Output:** open or closed, and when it opens next.

1. If the area has no hours of its own, it follows museum hours; kiosks only run
   while the museum is open, so answer **open**.
2. If today is Thanksgiving (the 4th Thursday of November), Christmas Day, or
   New Year's Day, answer **closed**.
3. Look up today's opening and closing times for the area (for example, the
   Garden: Friday 11 am – 8 pm, Saturday and Sunday 11 am – 5 pm, other days closed).
   If there are none today, answer **closed**.
4. If today is Christmas Eve or New Year's Eve, use the earlier closing time.
5. If opening time ≤ current time < closing time, answer **open**; otherwise **closed**.
6. To tell the visitor when it opens next: check today (if the opening time is still to come),
   then each of the next 14 days, and return the first opening found
   ("It opens on Friday at 11 am.").

## A4. Find the shortest route — Dijkstra's algorithm

We store the museum as a **graph**: every room or landmark is a *node*, and every
walkway between two places is an *edge* with a distance in metres.

**Input:** start area (where the kiosk is), goal area, step-free option, list of closed areas.
**Output:** the list of walkways to follow, or "no route".

1. Build the graph. Leave out walkways with stairs if the visitor chose a step-free
   route. Leave out walkways that lead into a closed area.
2. If start = goal, return an empty route (the visitor is already there).
3. Set the distance to the start as 0. Put the start in a priority queue.
4. While the queue is not empty:
   1. Take out the area with the **smallest** distance so far.
   2. If it was already visited, skip it. Otherwise mark it visited.
   3. If it is the goal, stop.
   4. For each walkway leaving this area: new distance = current distance + walkway length.
      If this is shorter than any distance known for the next area, save it, remember
      which walkway we came by, and add the next area to the queue.
5. If the goal was never reached, report "no route".
6. Start at the goal and follow the "came by" walkways backwards to the start.
   Reverse the list to get the route in walking order.

*Why Dijkstra?* It always finds the shortest route, it is fast for a small map
(about 20 areas), and a route with more turns can still be shorter (test T-D14).

## A5. Give landmark directions (getDirections)

**Input:** kiosk, item (or area), step-free option, current time.
**Output:** numbered step-by-step directions, or a friendly message.

1. Find the kiosk's area (the start) and the item's area (the goal).
2. If the item is **not on display**, stop and say so, with the reason
   (for example "It is on loan…"). Do not give directions. *(DR-F2)*
3. If the goal area is **closed** (A3), stop and say when it opens. *(DR-F5)*
4. Make a list of every other area that is closed now.
5. Find the shortest route with A4. If there is none, ask the visitor to see a member of staff.
6. For each walkway on the route, add its landmark sentence as a step, for example
   "Cross Gilbert Court to the passage that leads to the original library." *(DR-F3)*
   If two elevator rides come one after the other, keep only the last one
   ("Take the glass elevator down to the Lower Level.").
7. Add a final step: "You have arrived in the East Room (Ground Floor). Look for
   'Gutenberg Bible' in the glass case in the middle of the room."
8. Work out the walking time (distance ÷ 50 metres per minute, rounded up, at least 1 minute).
9. Return the steps, distance, time, and whether the route uses stairs.

## A6. Staff update an item

1. Staff open the staff screen and log in.
2. The server finds the staff account and checks the password against the stored
   salted hash. If it is wrong, refuse. If correct, create a random session token
   that expires after 1 hour.
3. For every change, check the session token. No valid token → refuse (401).
4. Check the input: title and accession number are required, the location must
   be a real area, the accession number must not belong to another item,
   the description is at most 2000 characters.
5. If there are errors, show them and do not save.
6. Save to the central database. Because every kiosk reads from the same database,
   the change appears on all kiosks straight away. Moving an item = changing its
   location, so directions follow the move. *(UR-F6)*

## A7. Idle reset of the kiosk

1. Start a 60-second timer when the kiosk screen opens.
2. Every time the visitor touches the screen or types, restart the timer.
3. When the timer runs out: stop any speech, audio, or video; clear the search;
   switch back to English, normal text size, and normal contrast; show the home screen.
