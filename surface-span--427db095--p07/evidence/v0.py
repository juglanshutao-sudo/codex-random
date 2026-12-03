"""V0 falsification probe. Standalone, stdlib-only. Run from the project root."""
import json

# A contraction, a nonprinting empty node, and a decomposed accented grapheme.
rows = [
    ("1-2", "du", False),
    ("1", "de", False),
    ("2", "le", False),
    ("2.1", "est", False),
    ("3", "cafe\u0301", True),
    ("4", "。", False),
]
gold = "du cafe\u0301。"
baseline = " ".join(form for key, form, _ in rows if key.isdecimal())
covered = set()
surface = []
for key, form, no_space in rows:
    if "-" in key:
        start, stop = map(int, key.split("-"))
        covered.update(range(start, stop + 1))
    elif "." in key or int(key) in covered:
        continue
    surface.append((key, form, no_space))
text = ""
spans = []
for i, (key, form, no_space) in enumerate(surface):
    start, byte_start = len(text), len(text.encode())
    text += form
    spans.append([key, start, len(text), byte_start, len(text.encode())])
    if not no_space and i + 1 < len(surface):
        text += " "
assert text == gold and baseline != gold
assert spans == [["1-2", 0, 2, 0, 2], ["3", 3, 8, 3, 9], ["4", 8, 9, 9, 12]]
for (_, form, _), (_, a, b, c, d) in zip(surface, spans):
    assert gold[a:b] == gold.encode()[c:d].decode() == form
print(json.dumps(dict(integer_space_baseline=baseline, reconstructed=text, spans=spans), ensure_ascii=False, indent=2))
