"""Bounded, right-to-left underlay of a manually pointed verse."""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata


class InputError(ValueError):
    pass


HALVES = ("mediant", "termination")
ROLES = ("intonation", "tenor", "preparation", "accent", "tail")


def require(ok, message):
    if not ok:
        raise InputError(message)


def read_json(path):
    def unique(pairs):
        item = {}
        for key, value in pairs:
            require(key not in item, f"duplicate key: {key}")
            item[key] = value
        return item
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def fields(item, keys, name):
    require(isinstance(item, dict) and set(item) == set(keys), f"{name}: expected keys {', '.join(keys)}")


def label(s, name, limit):
    require(isinstance(s, str) and s == s.strip() and 1 <= len(s) <= limit
            and all(unicodedata.category(c)[0] in "LMN" or c in " ,.'’!?–-" for c in s),
            f"{name}: use 1–{limit} letters, digits, spaces or ordinary punctuation")


@dataclass(frozen=True)
class Syllable:
    text: str
    word: int
    stress: int


def syllables(line, half):
    require(isinstance(line, str) and line.strip() and len(line) <= 1500, f"{half}: empty or overly long text")
    result = []
    for word, token in enumerate(line.split(), 1):
        for raw in token.split("-"):
            stress = 2 if raw.startswith("*") else 1 if raw.startswith("?") else 0
            text = raw[1:] if stress else raw
            require(1 <= len(text) <= 24 and any(c.isalpha() for c in text)
                    and all(unicodedata.category(c)[0] in "LM" or c in "’',.!?:" for c in text)
                    and not text.startswith("?"),
                    f"{half} syllable {len(result)+1}: invalid token {raw!r}")
            result.append(Syllable(text, word, stress))
    require(len(result) <= 64, f"{half}: maximum 64 syllables")
    return result


def verse_data(data):
    fields(data, ("title", *HALVES, "locks"), "verse")
    label(data["title"], "title", 60)
    lines = {half: syllables(data[half], half) for half in HALVES}
    locks = {half: {} for half in HALVES}
    require(isinstance(data["locks"], list), "locks: expected array")
    for lock in data["locks"]:
        fields(lock, ("half", "syllable", "role", "reason"), "lock")
        h, pos, role = (lock[k] for k in ("half", "syllable", "role"))
        require(h in HALVES and type(pos) is int and 1 <= pos <= len(lines[h]), "lock: half or position out of range")
        require(role in ROLES and pos not in locks[h], f"{h} #{pos}: invalid or duplicate role lock")
        require(isinstance(lock["reason"], str) and lock["reason"].strip() and len(lock["reason"]) <= 200
                and lock["reason"].isprintable(), "lock: include a printable reason (1–200 characters)")
        locks[h][pos] = lock
    return lines, locks


def notes(s):
    return isinstance(s, str) and re.fullmatch("[a-m]{1,4}", s) is not None


def series(arr, n):
    return isinstance(arr, list) and len(arr) <= n and all(notes(s) for s in arr)


def tone_data(tone):
    fields(tone, ("name", "intonation", "tenor", *HALVES), "tone")
    label(tone["name"], "tone name", 60)
    require(series(tone["intonation"], 4) and notes(tone["tenor"]) and len(tone["tenor"]) == 1,
            "tone: intonation takes up to 4 clusters, tenor takes one pitch (a–m)")
    for h in HALVES:
        section = tone[h]
        fields(section, ("preparation", "accents"), h)
        require(series(section["preparation"], 3), f"{h}: invalid preparation (0–3 clusters)")
        acc = section["accents"]
        require(isinstance(acc, list) and 1 <= len(acc) <= 2, f"{h}: need 1 or 2 accents")
        for options in acc:
            require(isinstance(options, list) and 1 <= len(options) <= 3, f"{h}: need 1–3 tail variants")
            for tail, variant in enumerate(options):
                require(isinstance(variant, str) and len(variant.split()) == tail + 1
                        and series(variant.split(), 3), f"{h}: variant {tail} needs {tail+1} clusters of 1–4 pitches a–m")
    return tone


@dataclass(frozen=True)
class Fit:
    roles: tuple
    notes: tuple
    accents: tuple
    weight: int


def solve(seq, locks, tone, h):
    intro = tone["intonation"] if h == "mediant" else []
    prep = tone[h]["preparation"]
    blocks = tone[h]["accents"]
    n = len(seq)
    min_size = len(intro) + len(prep) + len(blocks)
    require(n >= min_size, f"{h}: {n} syllable(s), minimum {min_size} = {len(intro)} intonation + "
            f"{len(prep)} preparation + {len(blocks)} accent(s); short by {min_size-n}. "
            f"Text: {' '.join(s.text for s in seq)}")

    @lru_cache(None)
    def endings(count, end):
        if count == 0:
            return [((), ())] if end >= len(intro) + len(prep) else []
        paths = []
        for tail, variant in enumerate(blocks[count-1]):
            start = end - tail - 1
            if start < 0:
                continue
            for roles, pitches in endings(count-1, start):
                paths.append((roles + ("accent",) + ("tail",)*tail, pitches + tuple(variant.split())))
        return paths

    fits = []
    rejected = []
    for endroles, endnotes in endings(len(blocks), n):
        recited = n - len(endroles) - len(prep) - len(intro)
        roles = tuple(["intonation"]*len(intro) + ["tenor"]*recited + ["preparation"]*len(prep)) + endroles
        pitches = tuple(intro + [tone["tenor"]]*recited + prep) + endnotes
        accents = tuple(i for i, role in enumerate(roles, 1) if role == "accent")
        errors = [(i, "accent needs * or ?") for i in accents if not seq[i-1].stress]
        errors += [(i, f"lock requests {item['role']}, formula gives {roles[i-1]}") for i, item in locks.items()
                   if roles[i-1] != item["role"]]
        if errors:
            rejected.append(sorted(errors))
        else:
            fits.append(Fit(roles, pitches, accents, sum(seq[i-1].stress for i in accents)))
    if not fits:
        nearest = min(rejected, key=lambda row: (len(row), row))
        witnesses = [f"#{i} {seq[i-1].text!r}: {why}" for i, why in nearest]
        raise InputError(f"{h}: no fit. Closest placement requires {len(nearest)} correction(s): " + " | ".join(witnesses))
    best = max(f.weight for f in fits)
    return sorted((f for f in fits if f.weight == best), key=lambda f: f.accents)
