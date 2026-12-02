"""Reproduce the initial seam experiment; the host UCD is used only here."""
import json
import unicodedata as ud


def norm(text):
    return ud.normalize("NFC", text)


def cut_at_starters(text):
    pieces = []
    current = ""
    for scalar in text:
        if not ud.combining(scalar):
            pieces.append(norm(current))
            current = ""
        current += scalar
    return "".join(pieces) + norm(current)


examples = {
    "latin": ["A", "\u0301"],
    "jamo": ["ᄀ", "ᅡ", "ᆨ"],
    "bengali": ["\u09c7", "\u09be"],
    "stable_tie": ["A\u0305", "\u0301"],
    "reorder": ["\u0301", "\u0323"],
    "single_exclusion": ["\u0344"],
}
rows = []
for name, chunks in examples.items():
    text = "".join(chunks)
    correct = norm(text)
    naive = "".join(map(norm, chunks))
    premature = cut_at_starters(text)
    rows.append(dict(name=name, chunks=chunks, whole=correct, naive=naive,
                     starter_cut=premature, naive_failed=correct != naive,
                     starter_cut_failed=correct != premature))
print(json.dumps(dict(host_ucd=ud.unidata_version, rows=rows), ensure_ascii=False, indent=2))
