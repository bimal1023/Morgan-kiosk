"""Tests for directions.py and hours.py (Owner: Deewash)."""

import unittest
from datetime import date, datetime

from museum import directions, hours, seed_data

# Fixed dates so the tests give the same answer on any day.
WEDNESDAY_NOON = datetime(2026, 11, 25, 12, 0)   # Garden closed (open Fri-Sun only)
FRIDAY_NOON = datetime(2026, 11, 27, 12, 0)      # Garden open 11 am - 8 pm
SATURDAY_6PM = datetime(2026, 11, 28, 18, 0)     # Garden closed at 5 pm on Saturday


def seed_areas():
    return [dict(a) for a in seed_data.AREAS]


def seed_paths():
    """Same shape as the database rows: one row per direction."""
    rows = []
    for a, b, distance, stairs, a_to_b, b_to_a in seed_data.PATHS:
        rows.append({"from_area": a, "to_area": b, "distance": distance, "stairs": stairs, "instruction": a_to_b})
        rows.append({"from_area": b, "to_area": a, "distance": distance, "stairs": stairs, "instruction": b_to_a})
    return rows


def item(title="Gutenberg Bible", area_id="EAST_ROOM", on_display=True, status_note="", spot="in the glass case"):
    return {"title": title, "area_id": area_id, "on_display": on_display, "status_note": status_note, "spot": spot}


def plan(start, target, now=WEDNESDAY_NOON, accessible=False, the_item=None):
    return directions.plan_directions(seed_areas(), seed_paths(), start, target, now=now,
                                      accessible=accessible, item=the_item)


class RouteTests(unittest.TestCase):
    def test_entrance_to_east_room_uses_landmarks(self):          # T-D1 (UR-F4, DR-F3)
        result = plan("ENTRANCE", "EAST_ROOM", the_item=item())
        self.assertTrue(result["ok"])
        self.assertEqual(result["area_ids"], ["ENTRANCE", "GILBERT_COURT", "PASSAGE", "ROTUNDA", "EAST_ROOM"])
        self.assertIn("Gilbert Court", result["steps"][0])
        self.assertIn("Rotunda", result["steps"][2])
        self.assertIn("Gutenberg Bible", result["steps"][-1])
        self.assertIn("in the glass case", result["steps"][-1])
        self.assertEqual(result["distance_m"], 60)

    def test_shortest_route_uses_stairs_when_allowed(self):       # T-D2
        result = plan("ENTRANCE", "THAW")
        self.assertTrue(result["uses_stairs"])
        self.assertIn("UPPER_LOBBY", result["area_ids"])
        self.assertNotIn("ELEVATOR_G", result["area_ids"])

    def test_step_free_route_uses_elevator(self):                 # T-D3 (UR-NF2)
        result = plan("ENTRANCE", "THAW", accessible=True)
        self.assertTrue(result["ok"])
        self.assertFalse(result["uses_stairs"])
        self.assertIn("ELEVATOR_G", result["area_ids"])
        self.assertTrue(any("elevator" in step.lower() for step in result["steps"]))

    def test_two_elevator_rides_become_one_step(self):            # T-D4
        result = plan("UPPER_LOBBY", "RESTROOMS", accessible=True)
        rides = [s for s in result["steps"] if s.startswith("Take the glass elevator")]
        self.assertEqual(rides, ["Take the glass elevator down to the Lower Level."])

    def test_already_there(self):                                 # T-D5
        result = plan("GILBERT_COURT", "GILBERT_COURT")
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["steps"]), 1)
        self.assertIn("You have arrived", result["steps"][0])

    def test_not_on_display_gets_no_directions(self):             # T-D6 (DR-F2)
        result = plan("ENTRANCE", "ENGELHARD",
                      the_item=item("Book of Hours", "ENGELHARD", on_display=False, status_note="On loan."))
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "not_on_display")
        self.assertIn("On loan.", result["message"])

    def test_garden_closed_on_wednesday(self):                    # T-D7 (DR-F5)
        result = plan("ENTRANCE", "GARDEN", now=WEDNESDAY_NOON)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "area_closed")
        self.assertIn("Friday at 11 am", result["message"])

    def test_garden_open_on_friday(self):                         # T-D8
        self.assertTrue(plan("ENTRANCE", "GARDEN", now=FRIDAY_NOON)["ok"])

    def test_garden_closed_saturday_evening(self):                # T-D9
        result = plan("ENTRANCE", "GARDEN", now=SATURDAY_6PM)
        self.assertFalse(result["ok"])
        self.assertIn("tomorrow at 11 am", result["message"])

    def test_unknown_place(self):                                 # T-D10
        self.assertEqual(plan("ENTRANCE", "NOWHERE")["reason"], "unknown_place")

    def test_every_area_reachable_from_every_kiosk(self):         # T-D11 (checks the sample map has no gaps)
        for kiosk in seed_data.KIOSKS:
            for area in seed_data.AREAS:
                for accessible in (False, True):
                    result = plan(kiosk["area_id"], area["id"], now=FRIDAY_NOON, accessible=accessible)
                    self.assertTrue(result["ok"], "%s -> %s (accessible=%s): %s"
                                    % (kiosk["id"], area["id"], accessible, result.get("message")))

    def test_every_path_has_both_directions(self):                # T-D12
        rows = seed_paths()
        pairs = {(p["from_area"], p["to_area"]) for p in rows}
        for a, b in pairs:
            self.assertIn((b, a), pairs)


class DijkstraTests(unittest.TestCase):
    """Small hand-made graphs to test the algorithm on its own."""

    def edge(self, a, b, d, stairs=False):
        return {"from_area": a, "to_area": b, "distance": d, "stairs": stairs, "instruction": a + "->" + b}

    def test_picks_shorter_of_two_routes(self):                   # T-D13
        graph = directions.build_graph([self.edge("A", "B", 10), self.edge("B", "D", 10),
                                        self.edge("A", "C", 1), self.edge("C", "D", 1)])
        route = directions.shortest_route(graph, "A", "D")
        self.assertEqual([p["to_area"] for p in route], ["C", "D"])

    def test_fewer_steps_is_not_always_shorter(self):             # T-D14
        graph = directions.build_graph([self.edge("A", "D", 100),
                                        self.edge("A", "B", 5), self.edge("B", "C", 5), self.edge("C", "D", 5)])
        self.assertEqual(len(directions.shortest_route(graph, "A", "D")), 3)

    def test_no_route_raises(self):                               # T-D15
        graph = directions.build_graph([self.edge("A", "B", 1)])
        with self.assertRaises(directions.NoRouteError):
            directions.shortest_route(graph, "A", "Z")

    def test_closed_area_is_not_walked_through(self):             # T-D16
        paths = [self.edge("A", "X", 1), self.edge("X", "D", 1), self.edge("A", "B", 5), self.edge("B", "D", 5)]
        graph = directions.build_graph(paths, closed_areas={"X"})
        self.assertEqual([p["to_area"] for p in directions.shortest_route(graph, "A", "D")], ["B", "D"])

    def test_no_step_free_route_message(self):                    # T-D17
        areas = [{"id": "A", "name": "A", "floor": 1, "hours": None},
                 {"id": "B", "name": "B", "floor": 2, "hours": None}]
        result = directions.plan_directions(areas, [self.edge("A", "B", 5, stairs=True)], "A", "B",
                                            now=FRIDAY_NOON, accessible=True)
        self.assertFalse(result["ok"])
        self.assertIn("step-free", result["message"])


class HoursTests(unittest.TestCase):
    garden = {"hours": {4: ("11:00", "20:00"), 5: ("11:00", "17:00"), 6: ("11:00", "17:00")}}

    def test_thanksgiving_dates(self):                            # T-H1
        self.assertEqual(hours.thanksgiving(2026), date(2026, 11, 26))
        self.assertEqual(hours.thanksgiving(2027), date(2027, 11, 25))

    def test_museum_closed_on_monday_and_holidays(self):          # T-H2
        self.assertIsNone(hours.hours_for(None, date(2026, 11, 30)))   # Monday
        self.assertIsNone(hours.hours_for(None, date(2026, 11, 26)))   # Thanksgiving
        self.assertIsNone(hours.hours_for(None, date(2026, 12, 25)))   # Christmas

    def test_christmas_eve_closes_early(self):                    # T-H3
        self.assertEqual(hours.hours_for(None, date(2026, 12, 24)), ("10:30", "16:00"))

    def test_friday_late_opening(self):                           # T-H4
        self.assertEqual(hours.hours_for(None, date(2026, 11, 27)), ("10:30", "20:00"))

    def test_garden_open_and_closing_edges(self):                 # T-H5 (boundary values)
        self.assertFalse(hours.is_area_open(self.garden, datetime(2026, 11, 27, 10, 59)))
        self.assertTrue(hours.is_area_open(self.garden, datetime(2026, 11, 27, 11, 0)))
        self.assertTrue(hours.is_area_open(self.garden, datetime(2026, 11, 27, 19, 59)))
        self.assertFalse(hours.is_area_open(self.garden, datetime(2026, 11, 27, 20, 0)))

    def test_area_without_own_hours_is_open(self):                # T-H6
        self.assertTrue(hours.is_area_open({"hours": None}, WEDNESDAY_NOON))

    def test_format_time(self):                                   # T-H7
        self.assertEqual(hours.format_time("11:00"), "11 am")
        self.assertEqual(hours.format_time("10:30"), "10:30 am")
        self.assertEqual(hours.format_time("20:00"), "8 pm")
        self.assertEqual(hours.format_time("12:00"), "12 pm")
        self.assertEqual(hours.format_time("00:15"), "12:15 am")

    def test_next_opening_before_opening_time_today(self):        # T-H8
        self.assertEqual(hours.next_opening_text(self.garden, datetime(2026, 11, 27, 9, 0)),
                         "It opens today at 11 am.")


if __name__ == "__main__":
    unittest.main()
