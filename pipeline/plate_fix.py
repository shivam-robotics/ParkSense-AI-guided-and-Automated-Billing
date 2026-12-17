import re
from collections import Counter

TO_DIGIT = {"O": "0", "I": "1", "S": "5", "B": "8"}
TO_LETTER = {"0": "O", "1": "I", "5": "S", "8": "B"}
PATTERNS = [(d, l) for d in (1, 2) for l in (1, 2, 3)]

def try_pattern(text, d, l):
    kinds = "LL" + "D" * d + "L" * l + "DDDD"
    if len(text) != len(kinds):
        return None
    out, fixes = "", 0
    for ch, kind in zip(text, kinds):
        new = ch
        if kind == "L" and ch.isdigit():
            new = TO_LETTER.get(ch)
        elif kind == "D" and ch.isalpha():
            new = TO_DIGIT.get(ch)
        if new is None:
            return None
        fixes += new != ch
        out += new
    return out, fixes

def clean_plate(raw):
    text = re.sub("[^A-Z0-9]", "", raw.upper())
    best = None
    for d, l in PATTERNS:
        r = try_pattern(text, d, l)
        if r and (best is None or r[1] < best[1]):
            best = r
    return best[0] if best else None

votes = {}

def add_read(track_id, raw):
    plate = clean_plate(raw)
    if plate:
        votes.setdefault(track_id, Counter())[plate] += 1

def best_plate(track_id):
    c = votes.get(track_id)
    return c.most_common(1)[0][0] if c else None