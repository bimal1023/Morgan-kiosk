"""
Sample museum data for the prototype.

Owner: Deewash & Bimal

IMPORTANT: this is SAMPLE data for a class prototype. The room layout is a
simplified version of the Morgan Library & Museum, and the accession numbers
are made up ("SAMPLE-0001"...). Before real use, Visitor Services and the
curators must check every room, walkway, and description (DR-NF4).

The data is loaded into the database the first time the server starts
(see database.py). Staff can change items afterwards from the staff screen.
"""

from xml.sax.saxutils import escape

# Floor numbers used in the database -> names shown on the kiosk.
FLOOR_NAMES = {0: "Lower Level", 1: "Ground Floor", 2: "Upper Floor"}

# ---------------------------------------------------------------------------
# AREAS = places on the floor plan (rooms, galleries, landmarks).
# x, y, w, h  = rectangle on the floor plan drawing (640 x 360 per floor).
# hint        = how a visitor recognises the place (used in directions).
# hours       = None  -> follows normal museum hours
#               dict  -> its own opening hours {weekday: (open, close)}
#                        weekday: Monday = 0 ... Sunday = 6
# ---------------------------------------------------------------------------
AREAS = [
    # ---- Ground Floor ----
    {"id": "ENTRANCE", "name": "Madison Avenue Entrance", "floor": 1, "kind": "landmark",
     "hint": "the main glass doors on Madison Avenue", "x": 20, "y": 140, "w": 100, "h": 80, "hours": None},
    {"id": "GILBERT_COURT", "name": "Gilbert Court", "floor": 1, "kind": "landmark",
     "hint": "the tall glass hall with trees and café tables", "x": 140, "y": 100, "w": 170, "h": 160, "hours": None},
    {"id": "SHOP", "name": "The Morgan Shop", "floor": 1, "kind": "service",
     "hint": "the shop beside Gilbert Court", "x": 140, "y": 20, "w": 170, "h": 65, "hours": None},
    {"id": "ELEVATOR_G", "name": "Glass Elevator (Ground Floor)", "floor": 1, "kind": "landmark",
     "hint": "the glass elevator at the back of Gilbert Court", "x": 140, "y": 275, "w": 80, "h": 65, "hours": None},
    {"id": "MS_GALLERY", "name": "Morgan Stanley Gallery", "floor": 1, "kind": "gallery",
     "hint": "the gallery off Gilbert Court", "x": 330, "y": 20, "w": 130, "h": 110, "hours": None},
    {"id": "PASSAGE", "name": "Passage to the Original Library", "floor": 1, "kind": "landmark",
     "hint": "the passage that joins Gilbert Court to the original library", "x": 330, "y": 145, "w": 135, "h": 70, "hours": None},
    {"id": "ROTUNDA", "name": "Rotunda", "floor": 1, "kind": "landmark",
     "hint": "the round entrance hall of the original library, with a painted ceiling", "x": 480, "y": 140, "w": 70, "h": 80, "hours": None},
    {"id": "EAST_ROOM", "name": "East Room", "floor": 1, "kind": "room",
     "hint": "Mr. Morgan's library, with three tiers of bookcases", "x": 480, "y": 235, "w": 140, "h": 105, "hours": None},
    {"id": "WEST_ROOM", "name": "West Room", "floor": 1, "kind": "room",
     "hint": "Mr. Morgan's study, with red walls", "x": 480, "y": 20, "w": 140, "h": 105, "hours": None},
    {"id": "NORTH_ROOM", "name": "North Room", "floor": 1, "kind": "room",
     "hint": "the small room behind the Rotunda", "x": 565, "y": 140, "w": 55, "h": 80, "hours": None},
    {"id": "GARDEN", "name": "The Morgan Garden", "floor": 1, "kind": "garden",
     "hint": "the outdoor garden through the glass doors", "x": 330, "y": 235, "w": 130, "h": 105,
     "hours": {4: ("11:00", "20:00"), 5: ("11:00", "17:00"), 6: ("11:00", "17:00")}},

    # ---- Upper Floor ----
    {"id": "ELEVATOR_U", "name": "Glass Elevator (Upper Floor)", "floor": 2, "kind": "landmark",
     "hint": "the glass elevator", "x": 140, "y": 275, "w": 80, "h": 65, "hours": None},
    {"id": "UPPER_LOBBY", "name": "Upper Floor Lobby", "floor": 2, "kind": "landmark",
     "hint": "the open landing at the top of the main staircase", "x": 140, "y": 100, "w": 170, "h": 160, "hours": None},
    {"id": "ENGELHARD", "name": "Engelhard Gallery", "floor": 2, "kind": "gallery",
     "hint": "the large gallery ahead of the landing", "x": 330, "y": 40, "w": 200, "h": 130, "hours": None},
    {"id": "THAW", "name": "Clare Eddy Thaw Gallery", "floor": 2, "kind": "gallery",
     "hint": "the small square gallery", "x": 330, "y": 200, "w": 140, "h": 120, "hours": None},

    # ---- Lower Level ----
    {"id": "ELEVATOR_L", "name": "Glass Elevator (Lower Level)", "floor": 0, "kind": "landmark",
     "hint": "the glass elevator", "x": 140, "y": 275, "w": 80, "h": 65, "hours": None},
    {"id": "LOWER_LOBBY", "name": "Lower Level Lobby", "floor": 0, "kind": "landmark",
     "hint": "the lobby at the bottom of the stairs", "x": 140, "y": 100, "w": 170, "h": 160, "hours": None},
    {"id": "GILDER_LEHRMAN", "name": "Gilder Lehrman Hall", "floor": 0, "kind": "room",
     "hint": "the concert hall", "x": 330, "y": 60, "w": 200, "h": 150, "hours": None},
    {"id": "RESTROOMS", "name": "Restrooms", "floor": 0, "kind": "service",
     "hint": "the restrooms", "x": 330, "y": 240, "w": 130, "h": 80, "hours": None},
]

# ---------------------------------------------------------------------------
# PATHS = walkways between two areas (the edges of the map graph).
# (area_a, area_b, distance_in_metres, uses_stairs,
#  instruction when walking a -> b, instruction when walking b -> a)
# ---------------------------------------------------------------------------
PATHS = [
    ("ENTRANCE", "GILBERT_COURT", 20, False,
     "Walk straight ahead through the doors into Gilbert Court, the tall glass hall with trees.",
     "Walk toward the glass doors at the front of the building to reach the Madison Avenue Entrance."),
    ("GILBERT_COURT", "SHOP", 10, False,
     "Walk to The Morgan Shop at the front side of Gilbert Court.",
     "Leave the Shop and step back into Gilbert Court."),
    ("GILBERT_COURT", "ELEVATOR_G", 15, False,
     "Walk to the glass elevator at the back of Gilbert Court.",
     "Step out of the glass elevator into Gilbert Court."),
    ("GILBERT_COURT", "MS_GALLERY", 15, False,
     "Walk past the café tables and enter the Morgan Stanley Gallery.",
     "Leave the Morgan Stanley Gallery and return to Gilbert Court."),
    ("GILBERT_COURT", "PASSAGE", 15, False,
     "Cross Gilbert Court to the passage that leads to the original library.",
     "Walk through the passage back into Gilbert Court."),
    ("PASSAGE", "ROTUNDA", 15, False,
     "Follow the passage into the Rotunda, the round hall with a painted ceiling.",
     "Leave the Rotunda through the passage toward Gilbert Court."),
    ("ROTUNDA", "EAST_ROOM", 10, False,
     "From the Rotunda, enter the East Room, the library with three tiers of bookcases.",
     "Leave the East Room and step back into the Rotunda."),
    ("ROTUNDA", "WEST_ROOM", 10, False,
     "From the Rotunda, enter the West Room, Mr. Morgan's study with red walls.",
     "Leave the West Room and step back into the Rotunda."),
    ("ROTUNDA", "NORTH_ROOM", 8, False,
     "Walk straight across the Rotunda into the North Room.",
     "Leave the North Room and step back into the Rotunda."),
    ("GILBERT_COURT", "GARDEN", 20, False,
     "Go through the glass doors at the side of Gilbert Court into The Morgan Garden.",
     "Go back through the glass doors into Gilbert Court."),
    ("GILBERT_COURT", "UPPER_LOBBY", 25, True,
     "Climb the main staircase in Gilbert Court to the Upper Floor.",
     "Walk down the main staircase to Gilbert Court."),
    ("GILBERT_COURT", "LOWER_LOBBY", 25, True,
     "Walk down the stairs in Gilbert Court to the Lower Level.",
     "Climb the stairs up to Gilbert Court."),
    ("ELEVATOR_G", "ELEVATOR_U", 10, False,
     "Take the glass elevator up to the Upper Floor.",
     "Take the glass elevator down to the Ground Floor."),
    ("ELEVATOR_G", "ELEVATOR_L", 10, False,
     "Take the glass elevator down to the Lower Level.",
     "Take the glass elevator up to the Ground Floor."),
    ("ELEVATOR_U", "UPPER_LOBBY", 10, False,
     "Step out of the elevator into the Upper Floor Lobby.",
     "Walk to the glass elevator beside the Upper Floor Lobby."),
    ("UPPER_LOBBY", "ENGELHARD", 15, False,
     "Walk ahead into the Engelhard Gallery, the large gallery in front of you.",
     "Leave the Engelhard Gallery and return to the Upper Floor Lobby."),
    ("UPPER_LOBBY", "THAW", 15, False,
     "Enter the Clare Eddy Thaw Gallery, the small square gallery.",
     "Leave the Thaw Gallery and return to the Upper Floor Lobby."),
    ("ELEVATOR_L", "LOWER_LOBBY", 10, False,
     "Step out of the elevator into the Lower Level Lobby.",
     "Walk to the glass elevator beside the Lower Level Lobby."),
    ("LOWER_LOBBY", "GILDER_LEHRMAN", 15, False,
     "Enter Gilder Lehrman Hall, the concert hall.",
     "Leave Gilder Lehrman Hall and return to the Lower Level Lobby."),
    ("LOWER_LOBBY", "RESTROOMS", 10, False,
     "Follow the signs to the Restrooms.",
     "Leave the Restrooms and return to the Lower Level Lobby."),
]

# Where each kiosk stands. The kiosk screen is opened as
#   http://<server>:8000/?kiosk=KIOSK_1
KIOSKS = [
    {"id": "KIOSK_1", "name": "Kiosk 1 - Madison Avenue Entrance", "area_id": "ENTRANCE"},
    {"id": "KIOSK_2", "name": "Kiosk 2 - Gilbert Court", "area_id": "GILBERT_COURT"},
    {"id": "KIOSK_3", "name": "Kiosk 3 - Upper Floor Lobby", "area_id": "UPPER_LOBBY"},
]

# ---------------------------------------------------------------------------
# ITEMS = objects in the collection (DR-F1 catalogue fields).
# media: list of (kind, file, caption, permission)
#   permission = False means the museum has no copyright/lender permission
#   yet, so the kiosk must NOT show it (DR-F4).
# ---------------------------------------------------------------------------
ITEMS = [
    {"accession_number": "SAMPLE-0001", "title": "Gutenberg Bible", "creator": "Johann Gutenberg (printer)",
     "date_made": "about 1455", "materials": "Ink on paper",
     "exhibition": "Treasures of the Original Library", "area_id": "EAST_ROOM",
     "spot": "in the glass case in the middle of the room", "on_display": True, "status_note": "",
     "description": "One of the first books printed in Europe with movable metal type. "
                    "Mr. Morgan collected early printed books, and this Bible is one of the "
                    "best known in the library.",
     "media": [("image", "item-1.svg", "Gutenberg Bible (sample image)", True)]},
    {"accession_number": "SAMPLE-0002", "title": "A Christmas Carol (manuscript)", "creator": "Charles Dickens",
     "date_made": "1843", "materials": "Ink on paper",
     "exhibition": "A Christmas Carol: Holiday Display", "area_id": "MS_GALLERY",
     "spot": "in the tall case facing the door", "on_display": True, "status_note": "",
     "description": "Dickens's own handwritten draft of his famous holiday story, full of his "
                    "crossings-out and changes. It is shown each year during the holiday season.",
     "media": [("image", "item-2.svg", "A Christmas Carol (sample image)", True)]},
    {"accession_number": "SAMPLE-0003", "title": "Portrait of J. Pierpont Morgan", "creator": "Frank Holl",
     "date_made": "1888", "materials": "Oil on canvas",
     "exhibition": "Treasures of the Original Library", "area_id": "WEST_ROOM",
     "spot": "above the fireplace", "on_display": True, "status_note": "",
     "description": "A painted portrait of the banker and collector who founded the library. "
                    "His study, the West Room, is kept much as he used it.",
     "media": [("image", "item-3.svg", "Portrait of J. Pierpont Morgan (sample image)", True)]},
    {"accession_number": "SAMPLE-0004", "title": "Stavelot Triptych", "creator": "Unknown Mosan artist",
     "date_made": "about 1156", "materials": "Gold, silver, enamel, and gems",
     "exhibition": "Treasures of the Original Library", "area_id": "NORTH_ROOM",
     "spot": "in the small case on the right", "on_display": True, "status_note": "",
     "description": "A small medieval altarpiece with folding wings, covered in gold and enamel. "
                    "It was made to hold precious relics.",
     "media": [("image", "item-4.svg", "Stavelot Triptych (sample image)", True)]},
    {"accession_number": "SAMPLE-0005", "title": "Lindau Gospels", "creator": "Unknown artists",
     "date_made": "about 880 (cover)", "materials": "Gold and jewels on a parchment book",
     "exhibition": "Treasures of the Original Library", "area_id": "EAST_ROOM",
     "spot": "in the case near the fireplace", "on_display": True, "status_note": "",
     "description": "A medieval book of the Gospels with a jeweled gold cover. "
                    "It was one of Mr. Morgan's most important early purchases.",
     "media": [("image", "item-5.svg", "Lindau Gospels (sample image)", True)]},
    {"accession_number": "SAMPLE-0006", "title": "Haffner Symphony (music manuscript)",
     "creator": "Wolfgang Amadeus Mozart", "date_made": "1782", "materials": "Ink on paper",
     "exhibition": "Music Manuscripts", "area_id": "THAW",
     "spot": "in the long case along the back wall", "on_display": True, "status_note": "",
     "description": "Mozart's own handwritten score for one of his symphonies. "
                    "You can see how quickly and neatly he wrote out the music.",
     "media": [("image", "item-6.svg", "Haffner Symphony (sample image)", True)]},
    {"accession_number": "SAMPLE-0007", "title": "Journal", "creator": "Henry David Thoreau",
     "date_made": "1837-1861", "materials": "Ink on paper",
     "exhibition": "Writers at Work", "area_id": "ENGELHARD",
     "spot": "in the first case on your left", "on_display": True, "status_note": "",
     "description": "Thoreau kept a journal for most of his adult life. These notebooks hold "
                    "the ideas he later used in his books.",
     # permission False -> this image must be hidden from visitors (DR-F4)
     "media": [("image", "item-7.svg", "Thoreau journal (sample image)", False)]},
    {"accession_number": "SAMPLE-0008", "title": "The Three Trees (etching)", "creator": "Rembrandt van Rijn",
     "date_made": "1643", "materials": "Etching on paper",
     "exhibition": "Drawings and Prints Through the Ages", "area_id": "ENGELHARD",
     "spot": "on the centre wall", "on_display": True, "status_note": "",
     "description": "A landscape print showing three trees on a hill under a stormy sky. "
                    "Rembrandt made it by drawing into a metal plate.",
     "media": [("image", "item-8.svg", "The Three Trees (sample image)", True)]},
    {"accession_number": "SAMPLE-0009", "title": "Cylinder Seal with a Hunting Scene",
     "creator": "Unknown Mesopotamian artist", "date_made": "about 1000 BC", "materials": "Stone",
     "exhibition": "Ancient Seals and Tablets", "area_id": "THAW",
     "spot": "in the small case by the entrance", "on_display": True, "status_note": "",
     "description": "A small carved stone that was rolled across wet clay to print a picture. "
                    "People used seals like this to sign documents.",
     "media": [("image", "item-9.svg", "Cylinder seal (sample image)", True)]},
    {"accession_number": "SAMPLE-0010", "title": "Book of Hours", "creator": "Unknown French artist",
     "date_made": "about 1500", "materials": "Ink and paint on parchment",
     "exhibition": "Drawings and Prints Through the Ages", "area_id": "ENGELHARD",
     "spot": "", "on_display": False,
     "status_note": "It is on loan to another museum until next spring.",
     "description": "A small prayer book with painted pictures for each part of the day.",
     "media": [("image", "item-10.svg", "Book of Hours (sample image)", True)]},
]

# Staff account for testing the prototype ONLY. Change it before real use.
DEMO_STAFF_USERNAME = "staff"
DEMO_STAFF_PASSWORD = "morgan-demo-2026"

# Colours for the placeholder images (one per item, in order).
_PLACEHOLDER_COLOURS = ["#6b3a2a", "#2f4b3a", "#7a2e2e", "#4a3b6b", "#7a5c1e",
                        "#2e4d6b", "#4f5a2a", "#3d3d3d", "#6b4a2e", "#5a2e4f"]


def placeholder_svg(title, creator, colour):
    """Build a simple SVG picture to stand in for a real photograph."""
    words = title.split()
    lines, current = [], ""
    for word in words:  # wrap the title onto lines of about 22 characters
        if current and len(current) + len(word) + 1 > 22:
            lines.append(current)
            current = word
        else:
            current = (current + " " + word).strip()
    lines.append(current)

    start_y = 290 - (len(lines) - 1) * 26
    title_svg = "".join(
        '<text x="400" y="%d" font-family="Georgia, serif" font-size="44" fill="#ffffff" '
        'text-anchor="middle">%s</text>' % (start_y + i * 52, escape(line))
        for i, line in enumerate(lines))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600" width="800" height="600">'
        '<rect width="800" height="600" fill="%s"/>'
        '<rect x="40" y="40" width="720" height="520" fill="none" stroke="#ffffff" '
        'stroke-opacity="0.5" stroke-width="4"/>'
        '%s'
        '<text x="400" y="%d" font-family="Helvetica, Arial, sans-serif" font-size="26" '
        'fill="#ffffff" fill-opacity="0.85" text-anchor="middle">%s</text>'
        '<text x="400" y="525" font-family="Helvetica, Arial, sans-serif" font-size="18" '
        'fill="#ffffff" fill-opacity="0.6" text-anchor="middle">Sample placeholder image</text>'
        '</svg>' % (colour, title_svg, start_y + len(lines) * 52 + 10, escape(creator))
    )
