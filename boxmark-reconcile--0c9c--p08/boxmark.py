#!/usr/bin/env python3
"""Boxmark Reconcile — offline, evidence-preserving container ID reconciliation."""
import argparse
from functools import lru_cache
import json
from math import prod
from string import ascii_uppercase, digits
import sys

LAYOUT = [ascii_uppercase] * 3 + ["JUZ"] + [digits] * 7
FAMILIES = ("0OQ", "1IL", "2Z", "5S", "6G", "8B")
VALUES = dict(zip(ascii_uppercase, (n for n in range(10, 39) if n % 11)))
VALUES.update({c: int(c) for c in digits})


class BadRead(ValueError):
    """Input cannot be interpreted as an eleven-slot transcription."""


def tokens_of(raw):
    if len(raw) > 1024 or not raw.isascii():
        raise BadRead("Use ASCII, up to 1024 characters per transcription.")
    text = raw.upper()
    tokens = []
    i = 0
    while i < len(text):
        char = text[i]
        if char in " -":
            i += 1
            continue
        if char in VALUES:
            tokens.append(char)
        elif char == "[":
            end = text.find("]", i + 1)
            choices = text[i + 1:end] if end >= 0 else ""
            if len(set(choices)) < 2 or any(c not in VALUES for c in choices):
                raise BadRead(f"Invalid alternative group starting at character {i + 1}. Use e.g. [68].")
            tokens.append("[" + choices + "]")
            i = end
        else:
            raise BadRead(f"Unexpected character at offset {i + 1}: {char!r}.")
        i += 1
    if len(tokens) != 11:
        raise BadRead(f"Expected 11 slots including the observed check digit; got {len(tokens)}.")
    return tokens


def parse_read(raw, permissions):
    tokens = tokens_of(raw)
    domains = []
    for position, (token, alphabet) in enumerate(zip(tokens, LAYOUT), 1):
        seen = set(token.strip("[]"))
        offered = set(seen)
        if position in permissions:
            for family in FAMILIES:
                if seen.intersection(family):
                    offered.update(family)
        domains.append("".join(c for c in alphabet if c in offered))
    return dict(raw=raw, tokens=tokens, ocr_positions=sorted(permissions), domains=domains)


def checksum(body):
    total = sum(VALUES[c] * (1 << i) for i, c in enumerate(body))
    residue = total % 11
    return dict(weighted_sum=total, remainder=residue, expected_digit=str(residue % 10))


def solve(domains, limit):
    """Suffix counts and reachable prefixes avoid enumerating the Cartesian product."""
    @lru_cache(None)
    def count(i, residue):
        if i == 10:
            return int(str(residue % 10) in domains[10])
        return sum(count(i + 1, step(i, residue, c)) for c in domains[i])

    def step(i, residue, c):
        return (residue + (VALUES[c] << i)) % 11

    witnesses = []

    def collect(i, residue, prefix):
        if len(witnesses) >= limit:
            return
        if i == 10:
            witnesses.append(prefix + str(residue % 10))
            return
        for c in domains[i]:
            rem = step(i, residue, c)
            if count(i + 1, rem):
                collect(i + 1, rem, prefix + c)
            if len(witnesses) >= limit:
                return

    total = count(0, 0)
    if total:
        collect(0, 0, "")
    # Derive support from all viable paths, even when only one witness is shown.
    support = []
    reachable = {0} if total else set()
    for i in range(10):
        viable_chars = set()
        next_reachable = set()
        for residue in reachable:
            for c in domains[i]:
                rem = step(i, residue, c)
                if count(i + 1, rem):
                    viable_chars.add(c)
                    next_reachable.add(rem)
        support.append("".join(sorted(viable_chars)))
        reachable = next_reachable
    support.append("".join(sorted({str(r % 10) for r in reachable})))
    return total, witnesses, support


def describe_read(raw, permissions):
    try:
        record = parse_read(raw, permissions)
    except BadRead as error:
        return dict(raw=raw, ocr_positions=sorted(permissions), error=str(error))
    domains = record["domains"]
    record["legal_combinations"] = prod(map(len, domains))
    record["valid_count"] = solve(domains, 0)[0]
    record["unreadable_positions"] = [i for i, domain in enumerate(domains, 1) if not domain]
    if all(len(domain) == 1 for domain in domains[:10]):
        record["body_check"] = checksum("".join(domains[:10]))
    return record


def witness(code, reads):
    evidence = {}
    for name, read in reads.items():
        choices = []
        for p, (token, char) in enumerate(zip(read["tokens"], code), 1):
            if token == char:
                continue
            reason = "declared" if char in token else "permitted_ocr"
            choices.append(dict(position=p, observed=token, used=char, basis=reason))
        evidence[name] = choices
    return dict(code=code, check=checksum(code[:10]), choices=evidence)


def explain_conflict(reads, common):
    """Show how two individually viable readings fail together."""
    local_codes = {}
    support = {}
    for name, read in reads.items():
        _, examples, support[name] = solve(read["domains"], 1)
        local_codes[name] = examples[0]
    differences = []
    for i in range(11):
        a, b = reads["A"]["domains"][i], reads["B"]["domains"][i]
        if a == b and support["A"][i] == support["B"][i]:
            continue
        differences.append(dict(position=i+1, a_token=reads["A"]["tokens"][i],
                                b_token=reads["B"]["tokens"][i], a_valid=support["A"][i],
                                b_valid=support["B"][i], common_glyphs=common[i]))
    count = prod(map(len, common))
    result = dict(kind="checksum_after_intersection" if count else "disjoint_positions",
                  common_combinations=count, individual_witnesses=local_codes,
                  positions=differences)
    if count:
        # Each slot overlaps but no assignment passes; show one rejected assignment.
        example = "".join(domain[0] for domain in common)
        result["rejected_example"] = dict(observation=example,
                                          observed_digit=example[-1], **checksum(example[:10]))
    return result


def reconcile(first, second=None, *, allow_a=(), allow_b=(), limit=8):
    """Reconcile text readings. Invalid API options raise ValueError; bad readings are reported."""
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("--limit must be in 1..100")
    if not isinstance(first, str) or (second is not None and not isinstance(second, str)):
        raise ValueError("readings must be strings")
    allow_a, allow_b = checked_permissions(allow_a), checked_permissions(allow_b)
    if allow_b and second is None:
        raise ValueError("--ocr-b requires a second reading")
    reads = {"A": describe_read(first, allow_a)}
    if second is not None:
        reads["B"] = describe_read(second, allow_b)
    result = dict(schema=1, reads=reads, witnesses=[], witness_limit=limit)
    if any("error" in r for r in reads.values()):
        return dict(result, status="input_error", reason="malformed_read", count=None)
    common = ["".join(sorted(set.intersection(*(set(r["domains"][i]) for r in reads.values()))))
              for i in range(11)]
    count, codes, support = solve(common, limit)
    result.update(count=count, witnesses=[witness(c, reads) for c in codes],
                  omitted=count-len(codes),
                  differing_positions={str(i): d for i, d in enumerate(support, 1) if len(d) > 1},
                  incompatible_positions=[i for i, d in enumerate(common, 1) if not d])
    if not count:
        if any(r["valid_count"] == 0 for r in reads.values()):
            reason = "position_type" if any(r["unreadable_positions"] for r in reads.values()) else "checksum_mismatch"
            return dict(result, status="rejected", reason=reason)
        return dict(result, status="conflict", reason="no_shared_valid_code",
                    conflict=explain_conflict(reads, common))
    if count > 1:
        return dict(result, status="ambiguous", reason="multiple_valid_codes")
    exact = all(r["tokens"] == list(codes[0]) for r in reads.values())
    return dict(result, status="literal_match" if exact else "unique_review",
                reason="literal_checksum_match" if exact else "one_supported_candidate")


def print_report(report):
    print(f"{report['status']}  |  {report['reason']}")
    for name, read in report["reads"].items():
        print(f"  {name}: {read['raw']!r}")
        if "error" in read:
            print(f"     {read['error']}")
        else:
            print(f"     {read['valid_count']} valid / {read['legal_combinations']} slot combinations")
            if read["unreadable_positions"]:
                print(f"     No permitted glyph at positions {read['unreadable_positions']}")
            if "body_check" in read:
                ck = read["body_check"]
                print(f"     Body sum {ck['weighted_sum']} mod 11 = {ck['remainder']}; check digit {ck['expected_digit']}")
    if report["count"] is None:
        return
    print(f"  Shared candidates: {report['count']}")
    for w in report["witnesses"]:
        changes = [f"{name} pos {e['position']} {e['observed']} -> {e['used']} ({e['basis']})"
                   for name, entries in w["choices"].items() for e in entries]
        print("   ", w["code"], " / ".join(changes))
    if "conflict" in report:
        conflict = report["conflict"]
        local = conflict["individual_witnesses"]
        print(f"  Each fits separately: A {local['A']}, B {local['B']}")
        for row in conflict["positions"]:
            print(f"    pos {row['position']}: A {row['a_token']} (valid {row['a_valid']}),"
                  f" B {row['b_token']} (valid {row['b_valid']}), common glyphs {row['common_glyphs'] or 'none'}")
        if "rejected_example" in conflict:
            x = conflict["rejected_example"]
            print(f"  {conflict['common_combinations']} shared slot combinations, all fail checksum.")
            print(f"    Example {x['observation']}: recorded {x['observed_digit']}, expected {x['expected_digit']}")
    if report["omitted"]:
        print(f"  Additional candidates omitted: {report['omitted']}")
    if report["differing_positions"]:
        print("  Re-read position(s):", ", ".join(f"{p} [{d}]" for p,d in report["differing_positions"].items()))
    if report["incompatible_positions"]:
        print("  No shared glyph at position(s):", report["incompatible_positions"])


def checked_permissions(positions):
    try:
        positions = tuple(positions)
    except TypeError as exc:
        raise ValueError("OCR positions must be an iterable of integers 1..11") from exc
    if any(type(p) is not int or not 1 <= p <= 11 for p in positions):
        raise ValueError("OCR positions must be integers 1..11")
    return frozenset(positions)


def positions(value):
    try:
        result = {int(p) for p in value.split(",")}
        if not all(1 <= p <= 11 for p in result):
            raise ValueError
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected comma-separated slot numbers 1..11.") from exc
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog="Exit 0: literal match. 1: review or reject. 2: malformed input.")
    parser.add_argument("first", help="A reading; quote groups such as 'MSCU9721[09][56]1'")
    parser.add_argument("second", nargs="?", help="optional independent reading B")
    parser.add_argument("--ocr-a", type=positions, default=set(), metavar="SLOTS", help="permit glyph families at these slots in A")
    parser.add_argument("--ocr-b", type=positions, default=set(), metavar="SLOTS", help="permit glyph families at these slots in B")
    parser.add_argument("--limit", type=int, default=8, help="maximum printed witnesses, 1..100; counts remain exact")
    parser.add_argument("--json", action="store_true", help="write a JSON evidence record")
    args = parser.parse_args()
    try:
        report = reconcile(args.first, args.second, allow_a=args.ocr_a, allow_b=args.ocr_b, limit=args.limit)
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print_report(report)
    return {"literal_match": 0, "input_error": 2}.get(report["status"], 1)


if __name__ == "__main__":
    sys.exit(main())
