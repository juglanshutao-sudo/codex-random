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


def search(draft, budget=20000, show=0):
    parse_draft(draft)
    if type(budget) is not int or not 1 <= budget <= 250000:
        raise DraftError("budget must be between 1 and 250000 states")
    if type(show) is not int or not 0 <= show <= 12:
        raise DraftError("show must be between 0 and 12")
    signature, bank, locks = (draft[key] for key in ("signature", "bank", "locks"))
    words = sorted(bank)
    target = Counter(letters(draft["quote"]))
    fixed = Counter("".join(locks.values()))
    remaining = target - fixed
    report = {"status": "unsatisfiable", "count": 0, "count_exact": True, "states": 0,
              "remaining_after_locks": dict(sorted(remaining.items())), "locks": locks,
              "answers": None, "reason": ""}
    if show:
        report["candidates"] = []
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

    def branches(depth, inventory, used):
        for j in unlocked[depth][1]:
            if used & (1 << j):
                continue
            rest = tuple(a - b for a, b in zip(inventory, weights[j]))
            if min(rest) >= 0:
                yield j, rest, used | (1 << j)

    # Cache counts, not full word lists. When a budget ends mid-branch these
    # counts describe the visited prefix and provide lower bounds for the rest.
    @lru_cache(maxsize=None)
    def visit(depth, inventory, used):
        nonlocal capped
        if report["states"] >= budget:
            capped = True
            return 0
        report["states"] += 1
        if depth == len(unlocked):
            return int(not any(inventory))
        total = 0
        for _, rest, next_used in branches(depth, inventory, used):
            total += visit(depth + 1, rest, next_used)
            if capped:
                break
        return total

    initial_stock = tuple(remaining[c] for c in ascii_uppercase)
    total = visit(0, initial_stock, 0)
    report.update(count=total, count_exact=not capped)

    def at_rank(rank):
        # Each child covers a contiguous interval of completion numbers.
        # Descending using its cached size only materializes the requested path.
        inventory, used = initial_stock, 0
        answers = [locks.get(slot) for slot in ascii_uppercase[:len(signature)]]
        for depth, (slot, _) in enumerate(unlocked):
            for j, rest, next_used in branches(depth, inventory, used):
                count = visit(depth + 1, rest, next_used)
                if rank > count:
                    rank -= count
                    continue
                answers[slot] = words[j]
                inventory, used = rest, next_used
                break
        return answers

    if total:
        first = at_rank(1)
        report["answers"] = first
        for rank in range(1, min(show, total) + 1):
            answers = first if rank == 1 else at_rank(rank)
            differences = {ascii_uppercase[i]: {"from": old, "to": new, "clue": bank[new]}
                           for i, (old, new) in enumerate(zip(first, answers)) if old != new}
            revision = edition_revision(draft, answers)
            report["candidates"].append({"rank": rank, "answers": answers,
                                         "changes_from_first": differences,
                                         "selection": f"{rank}.{revision}"})
    if capped:
        report.update(status="budget", reason="state budget reached; count is a lower bound")
    elif total:
        report.update(status="solved", reason="complete enumeration in supplied bank")
    else:
        report["reason"] = "all candidate branches exhausted without an exact inventory match"
    return report


def edition_revision(draft, answers):
    return digest({"draft": draft, "answers": answers})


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
    revision = edition_revision(draft, answers)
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
