"""HTTP server and JSON API for the kiosk and staff screens."""

import json
import mimetypes
import os
import re
import sys
import traceback
from datetime import datetime
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import auth, directions, hours, search, seed_data
from .database import Database
from .seed_data import FLOOR_NAMES

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(os.path.dirname(BACKEND_DIR), "frontend")
MEDIA_DIR = os.path.join(FRONTEND_DIR, "media")
DEFAULT_DB_PATH = os.path.join(BACKEND_DIR, "data", "museum.db")
MAX_BODY_BYTES = 1_000_000
COOKIE_NAME = "staff_session"
LOCAL_ADDRESSES = {"127.0.0.1", "::1", "::ffff:127.0.0.1"}


def media_url(file):
    return "/static/media/" + file if file else None


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


class Request:
    def __init__(self, method, params, query, body, token, client=None):
        self.method = method
        self.params = params
        self.query = query
        self.body = body
        self.token = token
        self.client = client
        self.username = None

    def arg(self, name, default=""):
        values = self.query.get(name)
        return values[0] if values else default


class MuseumApp:
    def __init__(self, db, clock=datetime.now, demo_login=False):
        self.db = db
        self.sessions = auth.SessionStore()
        self.clock = clock
        self.demo_login = demo_login
        # (method, pattern, handler, staff_only)
        self.routes = [
            ("GET", r"/api/kiosks", self.api_kiosks, False),
            ("GET", r"/api/areas", self.api_areas, False),
            ("GET", r"/api/areas/(?P<area_id>[A-Z0-9_]+)/items", self.api_area_items, False),
            ("GET", r"/api/search", self.api_search, False),
            ("GET", r"/api/items/(?P<item_id>\d+)", self.api_item, False),
            ("GET", r"/api/directions", self.api_directions, False),
            ("POST", r"/api/staff/login", self.api_login, False),
            ("POST", r"/api/staff/demo-login", self.api_demo_login, False),
            ("POST", r"/api/staff/logout", self.api_logout, False),
            ("GET", r"/api/staff/me", self.api_me, True),
            ("GET", r"/api/staff/items", self.api_staff_items, True),
            ("POST", r"/api/staff/items", self.api_create_item, True),
            ("PUT", r"/api/staff/items/(?P<item_id>\d+)", self.api_update_item, True),
            ("DELETE", r"/api/staff/items/(?P<item_id>\d+)", self.api_delete_item, True),
            ("POST", r"/api/staff/items/(?P<item_id>\d+)/media", self.api_add_media, True),
            ("DELETE", r"/api/staff/media/(?P<media_id>\d+)", self.api_delete_media, True),
        ]

    def handle(self, method, path, query, body, token, client=None):
        path_matched = False
        for route_method, pattern, func, staff_only in self.routes:
            match = re.fullmatch(pattern, path)
            if not match:
                continue
            path_matched = True
            if route_method != method:
                continue
            req = Request(method, match.groupdict(), query, body, token, client)
            if staff_only:
                req.username = self.sessions.get(token)
                if req.username is None:
                    raise ApiError(401, "Please log in.")
            return func(req)
        if path_matched:
            raise ApiError(405, "Method not allowed.")
        raise ApiError(404, "Not found.")

    def public_item(self, item, areas_by_id=None):
        area = (areas_by_id or {}).get(item["area_id"]) or self.db.get_area(item["area_id"])
        media = self.db.get_media(item["id"], only_permitted=True)
        images = [m for m in media if m["kind"] == "image"]
        return {
            "id": item["id"],
            "accession_number": item["accession_number"],
            "title": item["title"],
            "creator": item["creator"],
            "date_made": item["date_made"],
            "materials": item["materials"],
            "exhibition": item["exhibition"],
            "description": item["description"],
            "area_id": item["area_id"],
            "area_name": area["name"] if area else "",
            "floor_name": FLOOR_NAMES.get(area["floor"], "") if area else "",
            "spot": item["spot"],
            "on_display": item["on_display"],
            "status_note": item["status_note"] if not item["on_display"] else "",
            "thumbnail": media_url(images[0]["file"]) if images else None,
        }

    def _get_item_or_404(self, item_id):
        item = self.db.get_item(int(item_id))
        if item is None:
            raise ApiError(404, "Item not found.")
        return item

    def api_kiosks(self, req):
        return 200, {"kiosks": self.db.get_kiosks()}

    def api_areas(self, req):
        now = self.clock()
        result = []
        for area in self.db.get_areas():
            result.append({
                "id": area["id"], "name": area["name"], "floor": area["floor"],
                "floor_name": FLOOR_NAMES.get(area["floor"], ""), "kind": area["kind"],
                "x": area["x"], "y": area["y"], "w": area["w"], "h": area["h"],
                "open": hours.is_area_open(area, now),
                "hours_text": hours.hours_today_text(area, now) if area["hours"] else "",
                "photo": media_url(area["photo"]), "photo_credit": area["photo_credit"],
            })
        links = {tuple(sorted((p["from_area"], p["to_area"]))) + (bool(p["stairs"]),) for p in self.db.get_paths()}
        return 200, {"areas": result, "floors": FLOOR_NAMES, "links": sorted(links)}

    def api_area_items(self, req):
        area = self.db.get_area(req.params["area_id"])
        if area is None:
            raise ApiError(404, "Area not found.")
        areas_by_id = {area["id"]: area}
        found = search.items_in_area(self.db.get_all_items(), area["id"])
        now = self.clock()
        closed_text = ""
        if not hours.is_area_open(area, now):
            closed_text = "%s is closed right now. %s" % (area["name"], hours.next_opening_text(area, now))
        return 200, {"area": {"id": area["id"], "name": area["name"],
                              "floor_name": FLOOR_NAMES.get(area["floor"], ""),
                              "open": not closed_text, "closed_text": closed_text,
                              "photo": media_url(area["photo"]), "photo_credit": area["photo_credit"]},
                     "items": [self.public_item(i, areas_by_id) for i in found]}

    def api_search(self, req):
        query = req.arg("q").strip()[:100]
        areas_by_id = {a["id"]: a for a in self.db.get_areas()}
        results = search.search_items(self.db.get_all_items(), query)
        return 200, {"query": query, "results": [self.public_item(i, areas_by_id) for i in results]}

    def api_item(self, req):
        item = self._get_item_or_404(req.params["item_id"])
        data = self.public_item(item)
        data["media"] = [{"kind": m["kind"], "url": media_url(m["file"]), "caption": m["caption"]}
                         for m in self.db.get_media(item["id"], only_permitted=True)]
        return 200, data

    def api_directions(self, req):
        kiosk = self.db.get_kiosk(req.arg("kiosk", "KIOSK_1"))
        if kiosk is None:
            raise ApiError(400, "Unknown kiosk.")
        accessible = req.arg("accessible") in ("1", "true", "yes")
        item = None
        if req.arg("item"):
            if not req.arg("item").isdigit():
                raise ApiError(400, "Item must be a number.")
            item = self._get_item_or_404(req.arg("item"))
            target_area_id = item["area_id"]
        elif req.arg("area"):
            target_area_id = req.arg("area")
        else:
            raise ApiError(400, "Say which item or area you want directions to.")
        result = directions.plan_directions(
            self.db.get_areas(), self.db.get_paths(), kiosk["area_id"], target_area_id,
            now=self.clock(), accessible=accessible, item=item)
        if result["ok"] and item is not None:
            images = [m for m in self.db.get_media(item["id"]) if m["kind"] == "image"]
            result["item_photo"] = media_url(images[0]["file"]) if images else None
            result["item_photo_credit"] = images[0]["caption"] if images else ""
        return 200, result

    def api_login(self, req):
        username = str(req.body.get("username", "")).strip()
        password = str(req.body.get("password", ""))
        staff = self.db.get_staff(username)
        if staff is None or not auth.check_password(password, staff["salt"], staff["password_hash"]):
            raise ApiError(401, "Wrong username or password.")
        return self._start_session(username)

    def api_demo_login(self, req):
        """Only with --demo-login, and only from the computer running the server."""
        if not self.demo_login or req.client not in LOCAL_ADDRESSES:
            raise ApiError(404, "Not found.")
        if self.db.get_staff(seed_data.DEMO_STAFF_USERNAME) is None:
            raise ApiError(404, "Not found.")
        return self._start_session(seed_data.DEMO_STAFF_USERNAME)

    def _start_session(self, username):
        token = self.sessions.create(username)
        cookie = "%s=%s; HttpOnly; SameSite=Strict; Path=/; Max-Age=%d" % (
            COOKIE_NAME, token, auth.SESSION_SECONDS)
        return 200, {"username": username}, {"Set-Cookie": cookie}

    def api_logout(self, req):
        self.sessions.delete(req.token)
        return 200, {"ok": True}, {"Set-Cookie": "%s=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0" % COOKIE_NAME}

    def api_me(self, req):
        return 200, {"username": req.username}

    def api_staff_items(self, req):
        items = self.db.get_all_items()
        for item in items:
            item["media"] = self.db.get_media(item["id"], only_permitted=False)
        return 200, {"items": items}

    def _clean_item(self, body, except_item_id=None):
        clean, errors = self.db.validate_item(body)
        if not errors and self.db.accession_in_use(clean["accession_number"], except_item_id):
            errors.append("Another item already uses that accession number.")
        if errors:
            raise ApiError(400, " ".join(errors))
        return clean

    def api_create_item(self, req):
        clean = self._clean_item(req.body)
        item_id = self.db.add_item(clean)
        return 201, self.db.get_item(item_id)

    def api_update_item(self, req):
        item_id = int(req.params["item_id"])
        self._get_item_or_404(item_id)
        clean = self._clean_item(req.body, except_item_id=item_id)
        self.db.update_item(item_id, clean)
        return 200, self.db.get_item(item_id)

    def api_delete_item(self, req):
        if not self.db.delete_item(int(req.params["item_id"])):
            raise ApiError(404, "Item not found.")
        return 200, {"ok": True}

    def api_add_media(self, req):
        item = self._get_item_or_404(req.params["item_id"])
        clean, errors = self.db.validate_media(req.body)
        if errors:
            raise ApiError(400, " ".join(errors))
        if not os.path.isfile(os.path.join(MEDIA_DIR, clean["file"])):
            raise ApiError(400, "File %s was not found in the frontend/media folder." % clean["file"])
        media_id = self.db.add_media(item["id"], clean)
        return 201, {"id": media_id}

    def api_delete_media(self, req):
        if not self.db.delete_media(int(req.params["media_id"])):
            raise ApiError(404, "Media not found.")
        return 200, {"ok": True}


def make_handler(app, quiet=False):
    class Handler(BaseHTTPRequestHandler):
        server_version = "MorganKiosk/1.0"

        def log_message(self, fmt, *args):
            if not quiet:
                sys.stderr.write("%s - %s\n" % (self.log_date_time_string(), fmt % args))

        def do_GET(self):
            self.dispatch("GET")

        def do_POST(self):
            self.dispatch("POST")

        def do_PUT(self):
            self.dispatch("PUT")

        def do_DELETE(self):
            self.dispatch("DELETE")

        def dispatch(self, method):
            url = urlparse(self.path)
            if url.path.startswith("/api/"):
                self.handle_api(method, url)
            elif method == "GET":
                self.serve_static(url.path)
            else:
                self.send_json(405, {"error": "Method not allowed."})

        def read_json_body(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length == 0:
                return {}
            if length > MAX_BODY_BYTES:
                raise ApiError(413, "Request is too large.")
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                raise ApiError(400, "Request body must be JSON.")
            if not isinstance(data, dict):
                raise ApiError(400, "Request body must be a JSON object.")
            return data

        def session_token(self):
            jar = cookies.SimpleCookie()
            try:
                jar.load(self.headers.get("Cookie", ""))
            except cookies.CookieError:
                return None
            return jar[COOKIE_NAME].value if COOKIE_NAME in jar else None

        def handle_api(self, method, url):
            try:
                body = self.read_json_body() if method in ("POST", "PUT") else {}
                result = app.handle(method, url.path, parse_qs(url.query), body, self.session_token(),
                                    self.client_address[0])
                status, payload = result[0], result[1]
                headers = result[2] if len(result) > 2 else {}
                self.send_json(status, payload, headers)
            except ApiError as e:
                self.send_json(e.status, {"error": e.message})
            except Exception:
                traceback.print_exc()
                self.send_json(500, {"error": "Something went wrong. Please try again."})

        def send_json(self, status, payload, headers=None):
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data)

        def serve_static(self, path):
            if path == "/staff/":
                # The pages use relative links, which only resolve from /staff.
                self.send_response(301)
                self.send_header("Location", "/staff")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if path in ("/", "/kiosk"):
                path = "/static/kiosk.html"
            elif path == "/staff":
                path = "/static/staff.html"
            if not path.startswith("/static/"):
                return self.send_json(404, {"error": "Not found."})
            # Block "../" tricks: the resolved file must stay inside frontend/.
            full = os.path.realpath(os.path.join(FRONTEND_DIR, path[len("/static/"):]))
            if not full.startswith(os.path.realpath(FRONTEND_DIR) + os.sep) or not os.path.isfile(full):
                return self.send_json(404, {"error": "Not found."})
            self.send_file(full)

        def send_file(self, full):
            content_type = mimetypes.guess_type(full)[0] or "application/octet-stream"
            if full.endswith(".svg"):
                content_type = "image/svg+xml"
            size = os.path.getsize(full)
            start, end = 0, size - 1
            # Range requests let audio and video stream.
            range_header = self.headers.get("Range")
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header or "")
            if match and size > 0 and (match.group(1) or match.group(2)):
                if match.group(1):
                    start = int(match.group(1))
                    end = int(match.group(2)) if match.group(2) else size - 1
                else:
                    start = max(0, size - int(match.group(2)))
                end = min(end, size - 1)
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", "bytes */%d" % size)
                    self.end_headers()
                    return
                self.send_response(206)
                self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
            else:
                self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            with open(full, "rb") as f:
                f.seek(start)
                remaining = end - start + 1
                while remaining > 0:
                    chunk = f.read(min(64 * 1024, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)

    return Handler


def create_server(host="127.0.0.1", port=8000, db_path=DEFAULT_DB_PATH, reset=False, quiet=False, clock=None,
                  demo_login=False):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    db = Database(db_path, media_dir=MEDIA_DIR)
    db.create(reset=reset)
    app = MuseumApp(db, clock=clock or datetime.now, demo_login=demo_login)
    server = ThreadingHTTPServer((host, port), make_handler(app, quiet=quiet))
    server.daemon_threads = True
    return server, app
