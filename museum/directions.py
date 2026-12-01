"""
Landmark directions (UR-F4 / SR-F3: getDirections(item)).

Owner: Deewash

The museum is stored as a graph:
  - each AREA (room, gallery, landmark) is a node
  - each PATH (walkway) is an edge with a distance in metres and a
    landmark-based sentence such as "Cross Gilbert Court to the passage..."

To give directions we:
  1. check the item can be visited (on display, area open)        DR-F2, DR-F5
  2. find the shortest route with Dijkstra's algorithm
     (skipping stairs for a step-free route, and closed areas)      UR-NF2
  3. turn the route into numbered steps that mention landmarks      DR-F3
"""

import heapq
import math

from . import hours
from .seed_data import FLOOR_NAMES

WALKING_METRES_PER_MINUTE = 50  # slow, relaxed museum walking pace


class NoRouteError(Exception):
    """Raised when there is no way to reach the destination."""


def build_graph(paths, accessible=False, closed_areas=()):
    """Turn the list of paths into {area_id: [paths leaving that area]}.

    accessible=True leaves out paths that use stairs.
    Paths that lead INTO a closed area are left out, so the route never
    passes through it.
    """
    graph = {}
    for path in paths:
        if accessible and path["stairs"]:
            continue
        if path["to_area"] in closed_areas:
            continue
        graph.setdefault(path["from_area"], []).append(path)
    return graph


def shortest_route(graph, start, goal):
    """Dijkstra's algorithm. Returns the list of paths to walk, in order.

    Returns [] if start == goal. Raises NoRouteError if goal cannot be reached.
    """
    if start == goal:
        return []
    best_distance = {start: 0}
    came_by = {}               # area -> the path we used to reach it
    queue = [(0, start)]       # (distance so far, area), smallest distance first
    visited = set()

    while queue:
        distance, area = heapq.heappop(queue)
        if area in visited:
            continue
        visited.add(area)
        if area == goal:
            break
        for path in graph.get(area, []):
            next_area = path["to_area"]
            new_distance = distance + path["distance"]
            if next_area not in best_distance or new_distance < best_distance[next_area]:
                best_distance[next_area] = new_distance
                came_by[next_area] = path
                heapq.heappush(queue, (new_distance, next_area))

    if goal not in came_by:
        raise NoRouteError("No route from %s to %s" % (start, goal))

    # Walk backwards from the goal to the start, then reverse.
    route = []
    area = goal
    while area != start:
        path = came_by[area]
        route.append(path)
        area = path["from_area"]
    route.reverse()
    return route


def is_elevator_ride(path):
    return path["from_area"].startswith("ELEVATOR_") and path["to_area"].startswith("ELEVATOR_")


def route_to_steps(route):
    """Turn the route into sentences.

    Two elevator rides in a row (Upper Floor -> Ground -> Lower Level) become
    one step: "Take the glass elevator down to the Lower Level."
    """
    steps = []
    previous = None
    for path in route:
        if previous is not None and is_elevator_ride(previous) and is_elevator_ride(path):
            steps[-1] = path["instruction"]   # replace the first ride with the final one
        else:
            steps.append(path["instruction"])
        previous = path
    return steps


def arrival_text(target_area, item=None):
    floor = FLOOR_NAMES.get(target_area["floor"], "")
    if item:
        where = (" " + item["spot"]) if item.get("spot") else ""
        return "You have arrived in the %s (%s). Look for \"%s\"%s." % (
            target_area["name"], floor, item["title"], where)
    return "You have arrived at the %s (%s)." % (target_area["name"], floor)


def plan_directions(areas, paths, start_area_id, target_area_id, now, accessible=False, item=None):
    """Main function used by the server.

    areas : list of area dicts (from the database)
    paths : list of path dicts
    item  : the item the visitor wants (optional; None when going to an area)
    Returns a dict. "ok" is False when we cannot give directions, with a
    friendly "message" for the visitor.
    """
    areas_by_id = {a["id"]: a for a in areas}
    start = areas_by_id.get(start_area_id)
    target = areas_by_id.get(target_area_id)
    if start is None or target is None:
        return {"ok": False, "reason": "unknown_place",
                "message": "Sorry, we could not find that place. Please ask a member of staff."}

    # DR-F2: never send visitors to items that are not on display.
    if item is not None and not item["on_display"]:
        note = (" " + item["status_note"]) if item.get("status_note") else ""
        return {"ok": False, "reason": "not_on_display",
                "message": "\"%s\" is not on display right now.%s" % (item["title"], note)}

    # DR-F5: closed areas.
    if not hours.is_area_open(target, now):
        return {"ok": False, "reason": "area_closed",
                "message": "%s is closed right now. %s" % (target["name"], hours.next_opening_text(target, now))}

    closed = {a["id"] for a in areas if a["id"] != start_area_id and not hours.is_area_open(a, now)}
    graph = build_graph(paths, accessible=accessible, closed_areas=closed)
    try:
        route = shortest_route(graph, start_area_id, target_area_id)
    except NoRouteError:
        if accessible:
            message = ("Sorry, we could not find a step-free route. "
                       "Please ask a member of staff, who will be happy to help.")
        else:
            message = "Sorry, we could not find a route. Please ask a member of staff."
        return {"ok": False, "reason": "no_route", "message": message}

    distance = sum(p["distance"] for p in route)
    steps = route_to_steps(route)
    steps.append(arrival_text(target, item))
    return {
        "ok": True,
        "from": start["name"],
        "to": target["name"],
        "to_floor": FLOOR_NAMES.get(target["floor"], ""),
        "steps": steps,
        "area_ids": [start_area_id] + [p["to_area"] for p in route],
        "distance_m": distance,
        "minutes": max(1, math.ceil(distance / WALKING_METRES_PER_MINUTE)),
        "accessible": accessible,
        "uses_stairs": any(p["stairs"] for p in route),
    }
