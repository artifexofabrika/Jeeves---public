"""Calories from common portions, labelled as an estimate.

"Four eggs and an ounce and a half of cheese" must price as four eggs and one and a
half ounces of cheese, and "a potato with an ounce of cheese" is two foods, not one.
So every food named in a line is priced, with the number written before it.
"""
import re

_NUMBERS = (
    ("a couple", 2.0), ("a half", 0.5), ("a few", 3.0), ("couple", 2.0),
    ("one", 1.0), ("two", 2.0), ("three", 3.0), ("four", 4.0), ("five", 5.0),
    ("six", 6.0), ("seven", 7.0), ("eight", 8.0), ("nine", 9.0), ("ten", 10.0),
    ("half", 0.5), ("a", 1.0), ("an", 1.0),
)

_TABLE = (
    (("eggs", "egg"), 72, "egg"),
    (("cheese",), 110, "oz"),
    (("bean soup", "soup"), 150, "cup"),
    (("chicken thighs", "chicken thigh", "thighs", "thigh"), 90, "thigh"),
    (("sourdough", "bread", "toast"), 120, "slice"),
    (("butter",), 100, "tbsp"),
    (("potato",), 160, "potato"),
    (("broccoli",), 10, "oz"),
    (("tofu",), 23, "oz"),
    (("rice",), 205, "cup"),
    (("pasta",), 220, "cup"),
    (("salad",), 80, "bowl"),
    (("coffee",), 5, "cup"),
    (("milk",), 150, "cup"),
    (("yogurt",), 150, "cup"),
    (("banana",), 105, "banana"),
    (("apple",), 95, "apple"),
    (("smoothie",), 250, "cup"),
    (("beer",), 150, "bottle"),
    (("wine",), 125, "glass"),
    (("almonds", "nuts"), 165, "oz"),
    (("protein bar", "bar"), 200, "bar"),
    (("chickpeas",), 130, "cup"),
)


def _number_before(text, at):
    """The quantity written before a food: the number with a unit after it, else
    the last number there is."""
    window = text[max(0, at - 44):at].lower()
    extra = 0.0
    if "and a half" in window:
        window = window.replace("and a half", " ")
        extra = 0.5
    # The quantity for this food comes after the last connector, so butter in
    # "two pieces of bread with butter" is one tablespoon, not two.
    mark = None
    for mark in re.finditer(r"(?:,|with|and|then)", window):
        pass
    if mark:
        window = window[mark.end():]
    words = "|".join(w for w, _ in _NUMBERS)
    unit = (r"(?:ounce|ounces|oz|cup|cups|tablespoon|tablespoons|tbsp|slice|slices|"
            r"piece|pieces|bowl|glass|bottle|of)")
    value = None
    for match in re.finditer(r"(\d+(?:\.\d+)?|" + words + r")\s*" + unit, window):
        token = match.group(1)
        value = float(token) if token.replace(".", "", 1).isdigit() else next(
            (n for w, n in _NUMBERS if w == token), 1.0)
    if value is None:
        found = None
        for found in re.finditer(r"(\d+(?:\.\d+)?|" + words + r")", window):
            pass
        if found:
            token = found.group(1)
            value = float(token) if token.replace(".", "", 1).isdigit() else next(
                (n for w, n in _NUMBERS if w == token), 1.0)
    if value is None:
        value = 1.0
    return value + extra


def estimates(body):
    """[(kcal, label)] for every food named in one logged line."""
    low = " " + (body or "").lower() + " "
    out = []
    used = []
    for words, per, portion in _TABLE:
        for word in words:
            at = low.find(" " + word)
            if at < 0:
                continue
            qty = _number_before(low, at)
            # One quantity cannot pay for two foods: "two pieces of bread with
            # butter" is two slices and one tablespoon.
            if qty in used and qty > 1:
                qty = 1.0
            used.append(qty)
            out.append((round(qty * per), "%s %g %s" % (word, qty, portion)))
            break
    return out


def estimate(body):
    """One figure for a line, or None if nothing in it can be priced."""
    parts = estimates(body)
    if not parts:
        return None
    return sum(k for k, _ in parts), ", ".join(label for _, label in parts)


def total(bodies):
    """(estimated kcal, priced parts, unpriced parts)."""
    kcal, priced, unpriced = 0, [], []
    for body in bodies or []:
        parts = estimates(body)
        if parts:
            for value, label in parts:
                kcal += value
                priced.append("%s %d" % (label, value))
        else:
            unpriced.append((body or "").strip()[:60])
    return kcal, priced, unpriced


def dedupe_identical(rows):
    """rows: [(stamp, body)] -> one body per distinct wording, newest kept."""
    seen = {}
    for stamp, body in rows:
        key = " ".join((body or "").lower().split())
        if not key:
            continue
        if key not in seen or stamp > seen[key][0]:
            seen[key] = (stamp, body)
    return [body for _, body in seen.values()]
