"""SQLite storage. Each call opens its own connection so server threads never share one."""

import json
import os
import sqlite3

from . import auth, seed_data

SCHEMA = """
CREATE TABLE IF NOT EXISTS areas (
    id      TEXT PRIMARY KEY,
    name    TEXT NOT NULL,
    floor   INTEGER NOT NULL,
    kind    TEXT NOT NULL,
    hint    TEXT NOT NULL,
    x INTEGER, y INTEGER, w INTEGER, h INTEGER,
    hours   TEXT,
    photo        TEXT NOT NULL DEFAULT '',
    photo_credit TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS paths (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    from_area   TEXT NOT NULL REFERENCES areas(id),
    to_area     TEXT NOT NULL REFERENCES areas(id),
    distance    INTEGER NOT NULL,
    stairs      INTEGER NOT NULL,
    instruction TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS kiosks (
    id      TEXT PRIMARY KEY,
    name    TEXT NOT NULL,
    area_id TEXT NOT NULL REFERENCES areas(id)
);
CREATE TABLE IF NOT EXISTS items (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    accession_number TEXT NOT NULL UNIQUE,
    title            TEXT NOT NULL,
    creator          TEXT NOT NULL DEFAULT '',
    date_made        TEXT NOT NULL DEFAULT '',
    materials        TEXT NOT NULL DEFAULT '',
    exhibition       TEXT NOT NULL DEFAULT '',
    description      TEXT NOT NULL DEFAULT '',
    area_id          TEXT NOT NULL REFERENCES areas(id),
    spot             TEXT NOT NULL DEFAULT '',
    on_display       INTEGER NOT NULL DEFAULT 1,
    status_note      TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS media (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id    INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL,
    file       TEXT NOT NULL,
    caption    TEXT NOT NULL DEFAULT '',
    permission INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS staff (
    username      TEXT PRIMARY KEY,
    salt          TEXT NOT NULL,
    password_hash TEXT NOT NULL
);
"""

ITEM_TEXT_FIELDS = ["accession_number", "title", "creator", "date_made", "materials",
                    "exhibition", "description", "area_id", "spot", "status_note"]
MEDIA_KINDS = {"image": (".jpg", ".jpeg", ".png", ".svg"), "audio": (".mp3",), "video": (".mp4",)}


class Database:
    def __init__(self, path, media_dir=None):
        self.path = path
        self.media_dir = media_dir

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def create(self, reset=False):
        if reset and os.path.exists(self.path):
            os.remove(self.path)
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            self._upgrade(conn)
            empty = conn.execute("SELECT COUNT(*) FROM areas").fetchone()[0] == 0
        if empty:
            self.load_sample_data()
        if self.media_dir:
            self.write_placeholder_images()

    @staticmethod
    def _upgrade(conn):
        """Bring a database made by an older version up to date."""
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(areas)")}
        if "photo" not in columns:
            conn.execute("ALTER TABLE areas ADD COLUMN photo TEXT NOT NULL DEFAULT ''")
            conn.execute("ALTER TABLE areas ADD COLUMN photo_credit TEXT NOT NULL DEFAULT ''")
            for area_id, (file, credit) in seed_data.AREA_PHOTOS.items():
                conn.execute("UPDATE areas SET photo = ?, photo_credit = ? WHERE id = ?", (file, credit, area_id))
        # Older sample data used item-N.svg placeholders; switch those rows to the photos.
        for number, item in enumerate(seed_data.ITEMS, start=1):
            _, file, caption, _ = item["media"][0]
            conn.execute("UPDATE media SET file = ?, caption = ? WHERE file = ? AND item_id IN "
                         "(SELECT id FROM items WHERE accession_number = ?)",
                         (file, caption, "item-%d.svg" % number, item["accession_number"]))

    def load_sample_data(self):
        with self.connect() as conn:
            for a in seed_data.AREAS:
                photo, credit = seed_data.AREA_PHOTOS.get(a["id"], ("", ""))
                conn.execute(
                    "INSERT INTO areas (id, name, floor, kind, hint, x, y, w, h, hours, photo, photo_credit) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (a["id"], a["name"], a["floor"], a["kind"], a["hint"], a["x"], a["y"],
                     a["w"], a["h"], json.dumps(a["hours"]) if a["hours"] else None, photo, credit))
            for a, b, distance, stairs, a_to_b, b_to_a in seed_data.PATHS:
                conn.execute("INSERT INTO paths (from_area, to_area, distance, stairs, instruction) "
                             "VALUES (?, ?, ?, ?, ?)", (a, b, distance, int(stairs), a_to_b))
                conn.execute("INSERT INTO paths (from_area, to_area, distance, stairs, instruction) "
                             "VALUES (?, ?, ?, ?, ?)", (b, a, distance, int(stairs), b_to_a))
            for k in seed_data.KIOSKS:
                conn.execute("INSERT INTO kiosks (id, name, area_id) VALUES (?, ?, ?)",
                             (k["id"], k["name"], k["area_id"]))
            for item in seed_data.ITEMS:
                cur = conn.execute(
                    "INSERT INTO items (accession_number, title, creator, date_made, materials, "
                    "exhibition, description, area_id, spot, on_display, status_note) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (item["accession_number"], item["title"], item["creator"], item["date_made"],
                     item["materials"], item["exhibition"], item["description"], item["area_id"],
                     item["spot"], int(item["on_display"]), item["status_note"]))
                for kind, file, caption, permission in item["media"]:
                    conn.execute("INSERT INTO media (item_id, kind, file, caption, permission) "
                                 "VALUES (?, ?, ?, ?, ?)", (cur.lastrowid, kind, file, caption, int(permission)))
            salt, password_hash = auth.hash_password(seed_data.DEMO_STAFF_PASSWORD)
            conn.execute("INSERT INTO staff (username, salt, password_hash) VALUES (?, ?, ?)",
                         (seed_data.DEMO_STAFF_USERNAME, salt, password_hash))

    def write_placeholder_images(self):
        os.makedirs(self.media_dir, exist_ok=True)
        colours = seed_data._PLACEHOLDER_COLOURS
        for number, item in enumerate(seed_data.ITEMS, start=1):
            for _, file, _, _ in item["media"]:
                target = os.path.join(self.media_dir, file)
                if file.endswith(".svg") and not os.path.exists(target):
                    svg = seed_data.placeholder_svg(item["title"], item["creator"],
                                                    colours[(number - 1) % len(colours)])
                    with open(target, "w", encoding="utf-8") as f:
                        f.write(svg)

    def get_areas(self):
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM areas ORDER BY floor DESC, id").fetchall()
        return [self._area_from_row(r) for r in rows]

    def get_area(self, area_id):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM areas WHERE id = ?", (area_id,)).fetchone()
        return self._area_from_row(row) if row else None

    @staticmethod
    def _area_from_row(row):
        area = dict(row)
        if area["hours"]:
            # JSON stores weekday keys as strings; turn them back into ints.
            area["hours"] = {int(day): tuple(span) for day, span in json.loads(area["hours"]).items()}
        return area

    def get_paths(self):
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM paths ORDER BY id")]

    def get_kiosks(self):
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM kiosks ORDER BY id")]

    def get_kiosk(self, kiosk_id):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM kiosks WHERE id = ?", (kiosk_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def _item_from_row(row):
        item = dict(row)
        item["on_display"] = bool(item["on_display"])
        return item

    def get_all_items(self):
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM items ORDER BY title").fetchall()
        return [self._item_from_row(r) for r in rows]

    def get_item(self, item_id):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return self._item_from_row(row) if row else None

    def validate_item(self, data):
        errors = []
        clean = {}
        for field in ITEM_TEXT_FIELDS:
            value = data.get(field, "")
            if value is None:
                value = ""
            if not isinstance(value, str):
                errors.append("%s must be text." % field)
                continue
            clean[field] = value.strip()
        if not errors:
            if not clean["title"]:
                errors.append("Title is required.")
            if not clean["accession_number"]:
                errors.append("Accession number is required.")
            if not self.get_area(clean["area_id"]):
                errors.append("Please choose a valid location on the floor plan.")
            if len(clean["description"]) > 2000:
                errors.append("Description is too long (2000 characters at most).")
        clean["on_display"] = bool(data.get("on_display", True))
        return clean, errors

    def add_item(self, clean):
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO items (accession_number, title, creator, date_made, materials, exhibition, "
                "description, area_id, spot, on_display, status_note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                tuple(clean[f] for f in ITEM_TEXT_FIELDS[:9]) + (int(clean["on_display"]), clean["status_note"]))
            return cur.lastrowid

    def update_item(self, item_id, clean):
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE items SET accession_number=?, title=?, creator=?, date_made=?, materials=?, "
                "exhibition=?, description=?, area_id=?, spot=?, on_display=?, status_note=? WHERE id=?",
                tuple(clean[f] for f in ITEM_TEXT_FIELDS[:9])
                + (int(clean["on_display"]), clean["status_note"], item_id))
            return cur.rowcount == 1

    def delete_item(self, item_id):
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
            return cur.rowcount == 1

    def accession_in_use(self, accession_number, except_item_id=None):
        with self.connect() as conn:
            row = conn.execute("SELECT id FROM items WHERE accession_number = ?",
                               (accession_number,)).fetchone()
        return row is not None and row["id"] != except_item_id

    def get_media(self, item_id, only_permitted=True):
        sql = "SELECT * FROM media WHERE item_id = ?"
        if only_permitted:
            sql += " AND permission = 1"
        with self.connect() as conn:
            rows = conn.execute(sql + " ORDER BY id", (item_id,)).fetchall()
        result = []
        for r in rows:
            m = dict(r)
            m["permission"] = bool(m["permission"])
            result.append(m)
        return result

    def validate_media(self, data):
        errors = []
        kind = data.get("kind")
        file = (data.get("file") or "").strip()
        if kind not in MEDIA_KINDS:
            errors.append("Type must be image, audio, or video.")
        elif not file.lower().endswith(MEDIA_KINDS[kind]):
            errors.append("A %s file must end with %s." % (kind, " or ".join(MEDIA_KINDS[kind])))
        if not file or "/" in file or "\\" in file or file.startswith("."):
            errors.append("Enter just the file name (the file goes in the frontend/media folder).")
        clean = {"kind": kind, "file": file, "caption": (data.get("caption") or "").strip(),
                 "permission": bool(data.get("permission", False))}
        return clean, errors

    def add_media(self, item_id, clean):
        with self.connect() as conn:
            cur = conn.execute("INSERT INTO media (item_id, kind, file, caption, permission) VALUES (?, ?, ?, ?, ?)",
                               (item_id, clean["kind"], clean["file"], clean["caption"], int(clean["permission"])))
            return cur.lastrowid

    def delete_media(self, media_id):
        with self.connect() as conn:
            return conn.execute("DELETE FROM media WHERE id = ?", (media_id,)).rowcount == 1

    def get_staff(self, username):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM staff WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None
