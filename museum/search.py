"""
Search (UR-F1 / SR-F1: searchItem(name)) and floor plan look-up (UR-F2).

Owner: Bimal

Visitors may type an item's name, the artist, or the exhibition. They may
type only part of a word (they are still typing) or misspell it
("guttenberg"). Each item gets a score; the best matches come first.
"""

import re
from difflib import SequenceMatcher

# More important fields count for more points.
FIELD_WEIGHTS = {
    "title": 5,
    "creator": 4,
    "exhibition": 3,
    "accession_number": 3,
    "materials": 1,
    "description": 1,
}

# Small words that would match almost everything, so we ignore them.
STOP_WORDS = {"the", "a", "an", "of", "and", "by", "in", "on", "to", "for", "with"}

TYPO_SIMILARITY = 0.8  # how alike two words must be to count as a typo match


def normalize(text):
    """Lower-case, turn punctuation into spaces, and squeeze spaces."""
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return text.strip()


def tokenize(text):
    return normalize(text).split()


def query_words(query):
    """Split the visitor's search into words, ignoring stop words.

    If the visitor typed ONLY stop words (e.g. "the"), keep them so we
    still have something to search for.
    """
    words = tokenize(query)
    useful = [w for w in words if w not in STOP_WORDS]
    return useful if useful else words


def word_points(word, field_words, weight):
    """How well one search word matches one field of an item."""
    if word in field_words:
        return weight * 2                       # whole word match
    if any(fw.startswith(word) for fw in field_words):
        return weight                           # start of a word ("gut" -> "gutenberg")
    if len(word) >= 4 and any(SequenceMatcher(None, word, fw).ratio() >= TYPO_SIMILARITY
                              for fw in field_words if len(fw) >= 4):
        return weight                           # small spelling mistake
    return 0


def score_item(item, words):
    """Total score for one item. 0 means it does not match."""
    field_words = {field: tokenize(item.get(field, "")) for field in FIELD_WEIGHTS}
    total = 0
    for word in words:
        best = max(word_points(word, field_words[f], w) for f, w in FIELD_WEIGHTS.items())
        if best == 0:
            return 0  # every search word must match somewhere
        total += best
    # Bonus when the whole search appears together in the title.
    if normalize(" ".join(words)) in normalize(item.get("title", "")):
        total += 10
    return total


def search_items(items, query, limit=20):
    """Return the items that match `query`, best match first.

    Items that are not on display are still returned (visitors may want to
    know), but they come after items of the same score that are on display.
    """
    words = query_words(query)
    if not words:
        return []
    scored = []
    for item in items:
        score = score_item(item, words)
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda pair: (-pair[0], not pair[1]["on_display"], pair[1]["title"].lower()))
    return [item for _, item in scored[:limit]]


def items_in_area(items, area_id):
    """Items shown in one area of the floor plan (UR-F2), on-display items first."""
    found = [item for item in items if item["area_id"] == area_id]
    found.sort(key=lambda item: (not item["on_display"], item["title"].lower()))
    return found
