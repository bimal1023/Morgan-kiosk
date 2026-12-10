"""End-to-end tests against a real server on a free port with a temporary database."""

import json
import os
import shutil
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from museum import seed_data
from museum.database import Database
from museum.server import ApiError, create_server

FRIDAY_NOON = datetime(2026, 11, 27, 12, 0)


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.server, cls.app = create_server(port=0, db_path=os.path.join(cls.tmp, "test.db"),
                                            reset=True, quiet=True, clock=lambda: FRIDAY_NOON)
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def request(self, method, path, body=None, cookie=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        if cookie:
            req.add_header("Cookie", cookie)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read()), resp.headers
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}"), e.headers

    def login(self):
        status, _, headers = self.request("POST", "/api/staff/login", {
            "username": seed_data.DEMO_STAFF_USERNAME, "password": seed_data.DEMO_STAFF_PASSWORD})
        self.assertEqual(status, 200)
        return headers["Set-Cookie"].split(";")[0]

    def test_kiosk_page_loads(self):  # T-W1
        with urllib.request.urlopen(self.base + "/") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn(b"Visitor Guide", resp.read())

    def test_search_item(self):  # T-W2
        status, data, _ = self.request("GET", "/api/search?q=dickens")
        self.assertEqual(status, 200)
        self.assertEqual(data["results"][0]["title"], "A Christmas Carol (manuscript)")
        self.assertEqual(data["results"][0]["area_name"], "Morgan Stanley Gallery")

    def test_get_directions(self):  # T-W3
        _, found, _ = self.request("GET", "/api/search?q=gutenberg")
        item_id = found["results"][0]["id"]
        status, data, _ = self.request("GET", "/api/directions?kiosk=KIOSK_1&item=%d" % item_id)
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["to"], "East Room")

    def test_directions_from_different_kiosks_differ(self):  # T-W4
        _, a, _ = self.request("GET", "/api/directions?kiosk=KIOSK_1&area=EAST_ROOM")
        _, b, _ = self.request("GET", "/api/directions?kiosk=KIOSK_3&area=EAST_ROOM")
        self.assertNotEqual(a["steps"], b["steps"])

    def test_bad_directions_requests(self):  # T-W5
        self.assertEqual(self.request("GET", "/api/directions?kiosk=NOPE&area=EAST_ROOM")[0], 400)
        self.assertEqual(self.request("GET", "/api/directions?kiosk=KIOSK_1")[0], 400)
        self.assertEqual(self.request("GET", "/api/directions?kiosk=KIOSK_1&item=abc")[0], 400)
        self.assertEqual(self.request("GET", "/api/directions?kiosk=KIOSK_1&item=99999")[0], 404)

    def test_floor_plan_area_items(self):  # T-W6
        status, data, _ = self.request("GET", "/api/areas/EAST_ROOM/items")
        self.assertEqual(status, 200)
        self.assertEqual({i["title"] for i in data["items"]}, {"Gutenberg Bible", "Lindau Gospels"})

    def test_media_without_permission_is_hidden(self):  # T-W7
        _, found, _ = self.request("GET", "/api/search?q=thoreau")
        _, item, _ = self.request("GET", "/api/items/%d" % found["results"][0]["id"])
        self.assertEqual(item["media"], [])
        self.assertIsNone(item["thumbnail"])

    def test_garden_shows_open_on_friday(self):  # T-W8
        _, data, _ = self.request("GET", "/api/areas")
        garden = next(a for a in data["areas"] if a["id"] == "GARDEN")
        self.assertTrue(garden["open"])
        self.assertEqual(garden["hours_text"], "Open today 11 am - 8 pm")

    def test_areas_have_photos_and_links(self):  # T-W17
        _, data, _ = self.request("GET", "/api/areas")
        east = next(a for a in data["areas"] if a["id"] == "EAST_ROOM")
        self.assertEqual(east["photo"], "/static/media/room-east.jpg")
        self.assertIn("CC0", east["photo_credit"])
        self.assertIn(["EAST_ROOM", "ROTUNDA", False], data["links"])
        self.assertIn(["GILBERT_COURT", "UPPER_LOBBY", True], data["links"])
        with urllib.request.urlopen(self.base + east["photo"]) as resp:
            self.assertEqual(resp.status, 200)

    def test_directions_include_item_photo(self):  # T-W18
        _, found, _ = self.request("GET", "/api/search?q=gutenberg")
        _, result, _ = self.request("GET", "/api/directions?kiosk=KIOSK_1&item=%d" % found["results"][0]["id"])
        self.assertEqual(result["item_photo"], "/static/media/item-gutenberg-bible.jpg")
        self.assertIn("Rob Shenk", result["item_photo_credit"])

    def test_demo_login_is_off_by_default(self):  # T-W19
        self.assertEqual(self.request("POST", "/api/staff/demo-login", {})[0], 404)

    def test_path_traversal_blocked(self):  # T-W9
        for path in ["/static/../backend/museum/auth.py", "/static/%2e%2e/data/museum.db", "/museum/server.py"]:
            try:
                with urllib.request.urlopen(self.base + path) as resp:
                    self.fail("%s should not be served (got %d)" % (path, resp.status))
            except urllib.error.HTTPError as e:
                self.assertEqual(e.code, 404)

    def test_20_kiosks_at_once_under_2_seconds(self):  # T-W10
        def one_kiosk(n):
            start = time.time()
            self.request("GET", "/api/search?q=gutenberg")
            self.request("GET", "/api/directions?kiosk=KIOSK_%d&area=THAW" % (n % 3 + 1))
            return time.time() - start
        with ThreadPoolExecutor(max_workers=20) as pool:
            times = list(pool.map(one_kiosk, range(20)))
        self.assertLess(max(times), 2.0, "slowest kiosk took %.2f s" % max(times))

    def test_staff_routes_need_login(self):  # T-W11
        self.assertEqual(self.request("GET", "/api/staff/items")[0], 401)
        self.assertEqual(self.request("POST", "/api/staff/items", {"title": "x"})[0], 401)
        self.assertEqual(self.request("DELETE", "/api/staff/items/1")[0], 401)
        self.assertEqual(self.request("GET", "/api/staff/items", cookie="staff_session=made-up")[0], 401)

    def test_wrong_password_rejected(self):  # T-W12
        status, data, _ = self.request("POST", "/api/staff/login", {"username": "staff", "password": "wrong"})
        self.assertEqual(status, 401)
        self.assertNotIn("Set-Cookie", data)

    def test_staff_add_move_and_delete_item(self):  # T-W13
        cookie = self.login()
        new_item = {"title": "Test Letter", "accession_number": "TEST-0001", "creator": "Test Writer",
                    "area_id": "WEST_ROOM", "description": "Added by a test.", "on_display": True}
        status, created, _ = self.request("POST", "/api/staff/items", new_item, cookie)
        self.assertEqual(status, 201)

        _, found, _ = self.request("GET", "/api/search?q=test%20letter")
        self.assertEqual(found["results"][0]["id"], created["id"])

        moved = dict(new_item, area_id="THAW")
        self.assertEqual(self.request("PUT", "/api/staff/items/%d" % created["id"], moved, cookie)[0], 200)
        _, route, _ = self.request("GET", "/api/directions?kiosk=KIOSK_1&item=%d" % created["id"])
        self.assertEqual(route["to"], "Clare Eddy Thaw Gallery")

        self.assertEqual(self.request("DELETE", "/api/staff/items/%d" % created["id"], cookie=cookie)[0], 200)
        _, found, _ = self.request("GET", "/api/search?q=test%20letter")
        self.assertEqual(found["results"], [])

    def test_staff_input_is_checked(self):  # T-W14
        cookie = self.login()
        status, data, _ = self.request("POST", "/api/staff/items",
                                       {"title": "", "accession_number": "", "area_id": "MOON"}, cookie)
        self.assertEqual(status, 400)
        self.assertIn("Title is required", data["error"])
        self.assertIn("valid location", data["error"])
        status, data, _ = self.request("POST", "/api/staff/items",
                                       {"title": "Copy", "accession_number": "SAMPLE-0001", "area_id": "EAST_ROOM"},
                                       cookie)
        self.assertEqual(status, 400)
        self.assertIn("already uses", data["error"])

    def test_staff_media_rules(self):  # T-W15
        cookie = self.login()
        bad = self.request("POST", "/api/staff/items/1/media", {"kind": "audio", "file": "clip.wav"}, cookie)
        self.assertEqual(bad[0], 400)
        sneaky = self.request("POST", "/api/staff/items/1/media", {"kind": "image", "file": "../x.png"}, cookie)
        self.assertEqual(sneaky[0], 400)
        missing = self.request("POST", "/api/staff/items/1/media", {"kind": "image", "file": "nothere.png"}, cookie)
        self.assertEqual(missing[0], 400)

    def test_logout_ends_session(self):  # T-W16
        cookie = self.login()
        self.assertEqual(self.request("GET", "/api/staff/me", cookie=cookie)[0], 200)
        self.request("POST", "/api/staff/logout", {}, cookie)
        self.assertEqual(self.request("GET", "/api/staff/me", cookie=cookie)[0], 401)


class DemoLoginTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.server, self.app = create_server(port=0, db_path=os.path.join(self.tmp, "test.db"),
                                              reset=True, quiet=True, demo_login=True)
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_demo_login_works_only_from_this_computer(self):  # T-W20
        req = urllib.request.Request(self.base + "/api/staff/demo-login", data=b"", method="POST")
        with urllib.request.urlopen(req) as resp:
            cookie = resp.headers["Set-Cookie"].split(";")[0]
        me = urllib.request.Request(self.base + "/api/staff/me", headers={"Cookie": cookie})
        with urllib.request.urlopen(me) as resp:
            self.assertEqual(json.loads(resp.read())["username"], seed_data.DEMO_STAFF_USERNAME)
        with self.assertRaises(ApiError) as ctx:
            self.app.handle("POST", "/api/staff/demo-login", {}, {}, None, "192.168.1.20")
        self.assertEqual(ctx.exception.status, 404)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "t.db"))
        self.db.create(reset=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_sample_data_loaded(self):  # T-B1
        self.assertEqual(len(self.db.get_all_items()), len(seed_data.ITEMS))
        self.assertEqual(len(self.db.get_paths()), 2 * len(seed_data.PATHS))
        item = self.db.get_all_items()[0]
        for field in ("accession_number", "title", "creator", "date_made", "materials", "area_id"):
            self.assertIn(field, item)

    def test_hours_keys_come_back_as_numbers(self):  # T-B2
        garden = self.db.get_area("GARDEN")
        self.assertIn(4, garden["hours"])
        self.assertEqual(garden["hours"][4], ("11:00", "20:00"))

    def test_create_twice_does_not_duplicate(self):  # T-B3
        self.db.create()
        self.assertEqual(len(self.db.get_all_items()), len(seed_data.ITEMS))

    def test_deleting_item_deletes_its_media(self):  # T-B4
        item_id = self.db.get_all_items()[0]["id"]
        self.assertTrue(self.db.get_media(item_id, only_permitted=False))
        self.db.delete_item(item_id)
        self.assertEqual(self.db.get_media(item_id, only_permitted=False), [])

    def test_old_database_is_upgraded(self):  # T-B6
        with self.db.connect() as conn:
            conn.execute("ALTER TABLE areas DROP COLUMN photo")
            conn.execute("ALTER TABLE areas DROP COLUMN photo_credit")
            conn.execute("UPDATE media SET file = 'item-1.svg' WHERE file = 'item-gutenberg-bible.jpg'")
        self.db.create()
        self.assertEqual(self.db.get_area("ROTUNDA")["photo"], "room-rotunda.jpg")
        files = [m["file"] for i in self.db.get_all_items() for m in self.db.get_media(i["id"], only_permitted=False)]
        self.assertIn("item-gutenberg-bible.jpg", files)
        self.assertNotIn("item-1.svg", files)

    def test_password_is_not_stored_in_plain_text(self):  # T-B5
        staff = self.db.get_staff(seed_data.DEMO_STAFF_USERNAME)
        self.assertNotIn(seed_data.DEMO_STAFF_PASSWORD, json.dumps(staff))


if __name__ == "__main__":
    unittest.main()
