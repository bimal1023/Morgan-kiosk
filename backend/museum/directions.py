"""Landmark directions: Dijkstra over areas (nodes) and walkways (edges)."""

import heapq
import math

from . import hours
from .seed_data import FLOOR_NAMES

WALKING_METRES_PER_MINUTE = 50


class NoRouteError(Exception):
    pass


def build_graph(paths, accessible=False, closed_areas=()):
    """{area_id: [outgoing paths]}, skipping stairs if accessible and paths into closed areas."""
    graph = {}
    for path in paths:
        if accessible and path["stairs"]:
            continue
        if path["to_area"] in closed_areas:
            continue
        graph.setdefault(path["from_area"], []).append(path)
    return graph


def shortest_route(graph, start, goal):
    if start == goal:
        return []
    best_distance = {start: 0}
    came_by = {}
    queue = [(0, start)]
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
    """One sentence per path; back-to-back elevator rides merge into one step."""
    return [text for text, _ in _group_steps(route)]


def _group_steps(route):
    """(instruction, [first, last] index into the route's area list) for each step."""
    steps = []
    previous = None
    for index, path in enumerate(route):
        if previous is not None and is_elevator_ride(previous) and is_elevator_ride(path):
            steps[-1] = (path["instruction"], [steps[-1][1][0], index + 1])
        else:
            steps.append((path["instruction"], [index, index + 1]))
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
    areas_by_id = {a["id"]: a for a in areas}
    start = areas_by_id.get(start_area_id)
    target = areas_by_id.get(target_area_id)
    if start is None or target is None:
        return {"ok": False, "reason": "unknown_place",
                "message": "Sorry, we could not find that place. Please ask a member of staff."}

    if item is not None and not item["on_display"]:
        note = (" " + item["status_note"]) if item.get("status_note") else ""
        return {"ok": False, "reason": "not_on_display",
                "message": "\"%s\" is not on display right now.%s" % (item["title"], note)}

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
    grouped = _group_steps(route)
    steps = [text for text, _ in grouped] + [arrival_text(target, item)]
    legs = [leg for _, leg in grouped] + [[len(route), len(route)]]
    return {
        "ok": True,
        "from": start["name"],
        "to": target["name"],
        "to_floor": FLOOR_NAMES.get(target["floor"], ""),
        "steps": steps,
        "area_ids": [start_area_id] + [p["to_area"] for p in route],
        "legs": legs,
        "distance_m": distance,
        "minutes": max(1, math.ceil(distance / WALKING_METRES_PER_MINUTE)),
        "accessible": accessible,
        "uses_stairs": any(p["stairs"] for p in route),
    }
