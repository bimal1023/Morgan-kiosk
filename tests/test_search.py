"""Tests for search.py (Owner: Bimal). Run: python3 -m unittest discover -s tests -v"""

import unittest

from museum import search


def make_items():
    """Small fixed list so the tests do not depend on the database."""
    return [
        {"id": 1, "title": "Gutenberg Bible", "creator": "Johann Gutenberg (printer)", "exhibition": "Treasures",
         "accession_number": "SAMPLE-0001", "materials": "Ink on paper", "description": "An early printed book.",
         "area_id": "EAST_ROOM", "on_display": True},
        {"id": 2, "title": "A Christmas Carol (manuscript)", "creator": "Charles Dickens",
         "exhibition": "A Christmas Carol: Holiday Display", "accession_number": "SAMPLE-0002",
         "materials": "Ink on paper", "description": "A holiday story.", "area_id": "MS_GALLERY", "on_display": True},
        {"id": 3, "title": "Haffner Symphony", "creator": "Wolfgang Amadeus Mozart", "exhibition": "Music Manuscripts",
         "accession_number": "SAMPLE-0006", "materials": "Ink on paper", "description": "A symphony score.",
         "area_id": "THAW", "on_display": True},
        {"id": 4, "title": "Book of Hours", "creator": "Unknown French artist",
         "exhibition": "Drawings and Prints", "accession_number": "SAMPLE-0010", "materials": "Parchment",
         "description": "A prayer book.", "area_id": "ENGELHARD", "on_display": False},
        {"id": 5, "title": "The Three Trees", "creator": "Rembrandt van Rijn", "exhibition": "Drawings and Prints",
         "accession_number": "SAMPLE-0008", "materials": "Etching", "description": "A landscape print.",
         "area_id": "ENGELHARD", "on_display": True},
    ]


def titles(results):
    return [item["title"] for item in results]


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.items = make_items()

    def test_search_by_name(self):                       # T-S1 (UR-F1)
        self.assertEqual(titles(search.search_items(self.items, "Gutenberg Bible"))[0], "Gutenberg Bible")

    def test_search_by_artist(self):                     # T-S2
        self.assertEqual(titles(search.search_items(self.items, "mozart")), ["Haffner Symphony"])

    def test_search_by_exhibition(self):                 # T-S3
        self.assertEqual(set(titles(search.search_items(self.items, "drawings and prints"))),
                         {"Book of Hours", "The Three Trees"})

    def test_capitals_and_punctuation_ignored(self):     # T-S4
        self.assertEqual(titles(search.search_items(self.items, "  CHRISTMAS-carol!! ")),
                         ["A Christmas Carol (manuscript)"])

    def test_partial_word_while_typing(self):            # T-S5
        self.assertEqual(titles(search.search_items(self.items, "gut")), ["Gutenberg Bible"])

    def test_small_spelling_mistake(self):               # T-S6
        self.assertEqual(titles(search.search_items(self.items, "guttenberg")), ["Gutenberg Bible"])

    def test_every_word_must_match(self):                # T-S7
        self.assertEqual(search.search_items(self.items, "mozart bible"), [])

    def test_stop_words_ignored(self):                   # T-S8
        self.assertEqual(titles(search.search_items(self.items, "the bible")), ["Gutenberg Bible"])

    def test_empty_search_returns_nothing(self):         # T-S9
        self.assertEqual(search.search_items(self.items, ""), [])
        self.assertEqual(search.search_items(self.items, "   !!  "), [])

    def test_no_match(self):                             # T-S10
        self.assertEqual(search.search_items(self.items, "dinosaur"), [])

    def test_not_on_display_listed_after_on_display(self):   # T-S11 (DR-F2)
        results = titles(search.search_items(self.items, "drawings"))
        self.assertEqual(results[-1], "Book of Hours")

    def test_title_match_ranks_above_description_match(self):  # T-S12
        items = self.items + [{"id": 6, "title": "Letter", "creator": "", "exhibition": "", "accession_number": "X",
                               "materials": "", "description": "Mentions the Gutenberg Bible.",
                               "area_id": "EAST_ROOM", "on_display": True}]
        self.assertEqual(titles(search.search_items(items, "gutenberg"))[0], "Gutenberg Bible")

    def test_items_in_area(self):                        # T-S13 (UR-F2)
        self.assertEqual(titles(search.items_in_area(self.items, "ENGELHARD")), ["The Three Trees", "Book of Hours"])
        self.assertEqual(search.items_in_area(self.items, "RESTROOMS"), [])


if __name__ == "__main__":
    unittest.main()
