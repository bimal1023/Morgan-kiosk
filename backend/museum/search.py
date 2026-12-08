"""Scored item search that tolerates partial words and small typos."""

import re
from difflib import SequenceMatcher

FIELD_WEIGHTS = {
    "title": 5,
    "creator": 4,
    "exhibition": 3,
    "accession_number": 3,
    "materials": 1,
    "description": 1,
}

STOP_WORDS = {"the", "a", "an", "of", "and", "by", "in", "on", "to", "for", "with"}

TYPO_SIMILARITY = 0.8


def normalize(text):
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return text.strip()


def tokenize(text):
    return normalize(text).split()


def query_words(query):
    """Drop stop words, unless the query is nothing but stop words."""
    words = tokenize(query)
    useful = [w for w in words if w not in STOP_WORDS]
    return useful if useful else words


def word_points(word, field_words, weight):
    if word in field_words:
        return weight * 2
    if any(fw.startswith(word) for fw in field_words):
        return weight
    if len(word) >= 4 and any(SequenceMatcher(None, word, fw).ratio() >= TYPO_SIMILARITY
                              for fw in field_words if len(fw) >= 4):
        return weight
    return 0


def score_item(item, words):
    """0 unless every word matches some field; bonus if the whole query is in the title."""
    field_words = {field: tokenize(item.get(field, "")) for field in FIELD_WEIGHTS}
    total = 0
    for word in words:
        best = max(word_points(word, field_words[f], w) for f, w in FIELD_WEIGHTS.items())
        if best == 0:
            return 0
        total += best
    if normalize(" ".join(words)) in normalize(item.get("title", "")):
        total += 10
    return total


def search_items(items, query, limit=20):
    """Best match first; on-display items win ties."""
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
    found = [item for item in items if item["area_id"] == area_id]
    found.sort(key=lambda item: (not item["on_display"], item["title"].lower()))
    return found
