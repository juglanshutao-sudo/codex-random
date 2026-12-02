"""Finite-bank double-acrostic construction and occurrence-level numbering."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from string import ascii_letters, ascii_uppercase
import json
import re


class DraftError(ValueError):
    pass


def digest(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(encoded.encode()).hexdigest()


def letters(text):
    return "".join(c.upper() for c in text if c in ascii_letters)


def field(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isascii() or not value.isprintable():
        raise DraftError(f"{label} must be 1..{limit} printable English characters")
    return value


def parse_draft(draft):
    fields = {"format", "title", "quote", "signature", "bank", "locks"}
    if not isinstance(draft, dict) or set(draft) != fields or draft["format"] != "weft-draft/1":
        raise DraftError("expected weft-draft/1 with title, quote, signature, bank and locks")
    field(draft["title"], "title", 36)
    quote = field(draft["quote"], "quote", 64)
    if not letters(quote):
        raise DraftError("the quotation needs at least one letter")
    signature = draft["signature"]
    if not isinstance(signature, str) or not re.fullmatch("[A-Z]{1,6}", signature):
        raise DraftError("signature must be 1..6 uppercase English letters")
    bank = draft["bank"]
    if not isinstance(bank, dict) or not 1 <= len(bank) <= 128:
        raise DraftError("bank must contain 1..128 different answer words")
    for word, clue in bank.items():
        if not re.fullmatch("[A-Z]{1,14}", word):
            raise DraftError(f"invalid answer {word!r}; use 1..14 uppercase letters")
        field(clue, f"clue for {word}", 64)
    locks = draft["locks"]
    if not isinstance(locks, dict):
        raise DraftError("locks must map slot letters to bank words")
    for slot, word in locks.items():
        if slot not in list(ascii_uppercase[:len(signature)]) or not isinstance(word, str) or word not in bank:
            raise DraftError(f"unknown slot or bank word in lock {slot}={word}")
        if word[0] != signature[ascii_uppercase.index(slot)]:
            raise DraftError(f"lock {slot}={word} has the wrong initial")
    return draft


def counts(word):
    return tuple(word.count(c) for c in ascii_uppercase)


def search(draft, budget=20000):
    parse_draft(draft)
    if type(budget) is not int or not 1 <= budget <= 250000:
        raise DraftError("budget must be between 1 and 250000 states")
    signature, bank, locks = (draft[key] for key in ("signature", "bank", "locks"))
    words = sorted(bank)
    target = Counter(letters(draft["quote"]))
    fixed = Counter("".join(locks.values()))
    remaining = target - fixed
    report = {"status": "unsatisfiable", "count": 0, "count_exact": True, "states": 0,
              "remaining_after_locks": dict(sorted(remaining.items())), "locks": locks,
              "answers": None, "reason": ""}
    if fixed - target:
        report["reason"] = f"locked answers overdraw {dict(sorted((fixed - target).items()))}"
        return report
    if len(set(locks.values())) != len(locks):
        report["reason"] = "two slots lock the same answer"
        return report
    unlocked = []
    for i, initial in enumerate(signature):
        if ascii_uppercase[i] in locks:
            continue
        choices = [j for j, w in enumerate(words) if w[0] == initial and w not in locks.values()
                   and not Counter(w) - remaining]
        if not choices:
            report["reason"] = f"slot {ascii_uppercase[i]} needs {initial}; no unused word fits remaining inventory"
            return report
        unlocked.append((i, choices))
    # Fewest choices first. The original slot indices remain attached for export.
    unlocked.sort(key=lambda entry: len(entry[1]))
    weights = [counts(w) for w in words]
    capped = False

    @lru_cache(maxsize=None)
    def visit(depth, inventory, used):
        nonlocal capped
        if report["states"] >= budget:
            capped = True
            return 0, None
        report["states"] += 1
        if depth == len(unlocked):
            return (0, None) if any(inventory) else (1, ())
        total, first = 0, None
        for j in unlocked[depth][1]:
            if used & (1 << j):
                continue
            rest = tuple(a - b for a, b in zip(inventory, weights[j]))
            if min(rest) < 0:
                continue
            count, tail = visit(depth + 1, rest, used | (1 << j))
            total += count
            if first is None and tail is not None:
                first = (j,) + tail
            if capped:
                break
        return total, first

    total, path = visit(0, tuple(remaining[c] for c in ascii_uppercase), 0)
    report.update(count=total, count_exact=not capped)
    if path is not None:
        answers = [locks.get(slot) for slot in ascii_uppercase[:len(signature)]]
        for (slot, _), j in zip(unlocked, path):
            answers[slot] = words[j]
        report["answers"] = answers
    if capped:
        report.update(status="budget", reason="state budget reached; count is a lower bound")
    elif total:
        report.update(status="solved", reason="complete enumeration in supplied bank")
    else:
        report["reason"] = "all candidate branches exhausted without an exact inventory match"
    return report


def bind(draft, answers):
    parse_draft(draft)
    if not isinstance(answers, list) or any(not isinstance(w, str) or w not in draft["bank"] for w in answers):
        raise DraftError("answer list contains an unknown word")
    if "".join(w[0] for w in answers) != draft["signature"] or len(set(answers)) != len(answers):
        raise DraftError("signature or answer uniqueness failed")
    if any(answers[ascii_uppercase.index(slot)] != word for slot, word in draft["locks"].items()):
        raise DraftError("selected answer disagrees with a lock")
    quote = letters(draft["quote"])
    if Counter("".join(answers)) != Counter(quote):
        raise DraftError("answers do not exactly consume quotation")
    revision = digest({"draft": draft, "answers": answers})
    # A repeated letter has a queue of distinct occurrence numbers. The revision
    # breaks left-to-right runs and prevents inheriting an old allocation after edits.
    positions = {}
    for c in set(quote):
        numbers = [n for n, v in enumerate(quote, 1) if v == c]
        positions[c] = sorted(numbers, key=lambda n: digest([revision, n]))
    rows = [[positions[c].pop() for c in w] for w in answers]
    return {"format": "weft-edition/1", "revision": revision, "draft": draft,
            "answers": answers, "numbers": rows}


def check(edition):
    if not isinstance(edition, dict) or edition.get("format") != "weft-edition/1":
        raise DraftError("expected a weft-edition/1 file")
    rebuilt = bind(edition.get("draft"), edition.get("answers"))
    if digest(rebuilt) != digest(edition):
        raise DraftError("edition revision or numbering differs from rebuilt draft")
    return rebuilt
