# Step (b) — Pseudocode

Pseudocode for each algorithm in `1_algorithms.md`. It is written in plain
structured English so it can be followed without knowing Python; the real code
follows it closely (the file names are given for each part).

---

## A1. SearchItem — `backend/museum/search.py` (Bimal)

```
CONSTANT FIELD_WEIGHTS ← {title: 5, creator: 4, exhibition: 3,
                          accession_number: 3, materials: 1, description: 1}
CONSTANT STOP_WORDS ← {the, a, an, of, and, by, in, on, to, for, with}

FUNCTION SearchItem(items, query)
    words ← SPLIT(LOWERCASE(REMOVE_PUNCTUATION(query)))
    useful ← words WITHOUT STOP_WORDS
    IF useful IS NOT EMPTY THEN words ← useful
    IF words IS EMPTY THEN RETURN empty list

    results ← empty list
    FOR EACH item IN items
        score ← ScoreItem(item, words)
        IF score > 0 THEN ADD (score, item) TO results
    END FOR

    SORT results BY score DESCENDING,
                 THEN on_display FIRST,
                 THEN title A–Z
    RETURN first 20 items of results
END FUNCTION

FUNCTION ScoreItem(item, words)
    total ← 0
    FOR EACH word IN words
        best ← 0
        FOR EACH (field, weight) IN FIELD_WEIGHTS
            fieldWords ← SPLIT(LOWERCASE(item.field))
            IF word IN fieldWords THEN points ← weight × 2
            ELSE IF some fieldWord STARTS WITH word THEN points ← weight
            ELSE IF LENGTH(word) ≥ 4 AND some fieldWord IS ≥ 80% SIMILAR TO word
                 THEN points ← weight
            ELSE points ← 0
            best ← MAX(best, points)
        END FOR
        IF best = 0 THEN RETURN 0          // every word must match somewhere
        total ← total + best
    END FOR
    IF JOIN(words) APPEARS IN LOWERCASE(item.title) THEN total ← total + 10
    RETURN total
END FUNCTION
```

## A2. ItemsInArea — `backend/museum/search.py` (Bimal)

```
FUNCTION ItemsInArea(items, areaId)
    found ← all items WHERE item.area_id = areaId
    SORT found BY on_display FIRST, THEN title A–Z
    RETURN found
END FUNCTION
```

## A3. IsAreaOpen — `backend/museum/hours.py` (Deewash)

```
FUNCTION Thanksgiving(year)
    first ← 1 November of year
    daysToThursday ← (3 − WEEKDAY(first)) MOD 7      // Monday = 0, Thursday = 3
    RETURN first + daysToThursday + 21 days
END FUNCTION

FUNCTION HoursFor(areaHours, day)
    IF day IN {Thanksgiving(day.year), 25 Dec, 1 Jan} THEN RETURN NONE
    table ← areaHours IF areaHours EXISTS ELSE MUSEUM_HOURS
    IF WEEKDAY(day) NOT IN table THEN RETURN NONE
    (openTime, closeTime) ← table[WEEKDAY(day)]
    IF day IS 24 Dec AND closeTime > "16:00" THEN closeTime ← "16:00"
    IF day IS 31 Dec AND closeTime > "17:00" THEN closeTime ← "17:00"
    RETURN (openTime, closeTime)
END FUNCTION

FUNCTION IsAreaOpen(area, now)
    IF area.hours IS EMPTY THEN RETURN TRUE
    span ← HoursFor(area.hours, DATE(now))
    IF span IS NONE THEN RETURN FALSE
    RETURN span.open ≤ TIME(now) < span.close
END FUNCTION
```

## A4. ShortestRoute (Dijkstra) — `backend/museum/directions.py` (Deewash)

```
FUNCTION BuildGraph(paths, accessible, closedAreas)
    graph ← empty map
    FOR EACH path IN paths
        IF accessible AND path.stairs THEN CONTINUE
        IF path.to_area IN closedAreas THEN CONTINUE
        ADD path TO graph[path.from_area]
    END FOR
    RETURN graph
END FUNCTION

FUNCTION ShortestRoute(graph, start, goal)
    IF start = goal THEN RETURN empty list
    bestDistance ← {start: 0}
    cameBy ← empty map
    visited ← empty set
    queue ← priority queue containing (0, start)

    WHILE queue IS NOT EMPTY
        (distance, area) ← REMOVE SMALLEST FROM queue
        IF area IN visited THEN CONTINUE
        ADD area TO visited
        IF area = goal THEN BREAK
        FOR EACH path IN graph[area]
            next ← path.to_area
            newDistance ← distance + path.distance
            IF next NOT IN bestDistance OR newDistance < bestDistance[next] THEN
                bestDistance[next] ← newDistance
                cameBy[next] ← path
                ADD (newDistance, next) TO queue
            END IF
        END FOR
    END WHILE

    IF goal NOT IN cameBy THEN RAISE NoRouteError

    route ← empty list
    area ← goal
    WHILE area ≠ start
        ADD cameBy[area] TO route
        area ← cameBy[area].from_area
    END WHILE
    RETURN REVERSE(route)
END FUNCTION
```

## A5. GetDirections — `backend/museum/directions.py` (Deewash)

```
FUNCTION GetDirections(areas, paths, startArea, targetArea, now, accessible, item)
    IF startArea OR targetArea IS UNKNOWN THEN
        RETURN failure "Sorry, we could not find that place."

    IF item EXISTS AND NOT item.on_display THEN                     // DR-F2
        RETURN failure item.title + " is not on display right now. " + item.status_note

    IF NOT IsAreaOpen(targetArea, now) THEN                         // DR-F5
        RETURN failure targetArea.name + " is closed right now. " + NextOpeningText(targetArea, now)

    closed ← all areas (except startArea) WHERE NOT IsAreaOpen(area, now)
    graph ← BuildGraph(paths, accessible, closed)
    TRY
        route ← ShortestRoute(graph, startArea, targetArea)
    ON NoRouteError
        IF accessible THEN RETURN failure "Sorry, we could not find a step-free route. Please ask staff."
        ELSE RETURN failure "Sorry, we could not find a route. Please ask staff."

    steps ← empty list
    previous ← NONE
    FOR EACH path IN route
        IF previous IS an elevator ride AND path IS an elevator ride THEN
            REPLACE last step WITH path.instruction                 // join elevator rides
        ELSE
            ADD path.instruction TO steps                           // DR-F3 landmark sentence
        previous ← path
    END FOR
    ADD "You have arrived in " + targetArea.name + ". Look for " + item.title + " " + item.spot TO steps

    distance ← SUM of path.distance in route
    minutes ← MAX(1, CEILING(distance / 50))
    RETURN success with steps, distance, minutes, usesStairs
END FUNCTION
```

## A6. StaffUpdateItem — `backend/museum/server.py`, `backend/museum/database.py` (shared)

```
FUNCTION Login(username, password)
    staff ← FIND staff WITH username
    IF staff IS NONE OR HASH(password, staff.salt) ≠ staff.password_hash THEN
        RETURN error 401 "Wrong username or password."
    token ← RANDOM 32-byte string
    SAVE token → (username, now + 1 hour)
    RETURN cookie with token
END FUNCTION

FUNCTION UpdateItem(token, itemId, data)
    IF token NOT VALID OR EXPIRED THEN RETURN error 401 "Please log in."
    IF item itemId DOES NOT EXIST THEN RETURN error 404
    errors ← empty list
    IF data.title IS EMPTY THEN ADD "Title is required." TO errors
    IF data.accession_number IS EMPTY THEN ADD "Accession number is required." TO errors
    IF data.area_id IS NOT A REAL AREA THEN ADD "Please choose a valid location." TO errors
    IF another item HAS data.accession_number THEN ADD "Another item already uses that accession number." TO errors
    IF errors IS NOT EMPTY THEN RETURN error 400 errors
    SAVE data TO items WHERE id = itemId            // all kiosks read the same database
    RETURN the saved item
END FUNCTION
```

## A7. IdleReset — `frontend/js/kiosk.js` (Bimal)

```
CONSTANT IDLE_SECONDS ← 60

WHEN the kiosk screen opens
    StartTimer()

WHEN the visitor touches the screen OR presses a key
    StartTimer()

PROCEDURE StartTimer()
    CANCEL the current timer
    AFTER IDLE_SECONDS seconds DO StartOver()
END PROCEDURE

PROCEDURE StartOver()
    STOP speech, audio and video
    CLEAR the search text and screen history
    SET language ← English, text size ← normal, contrast ← normal, step-free ← off
    SHOW the home screen
END PROCEDURE
```
