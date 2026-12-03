"""Audit usable gettext translation slots across two release snapshots."""
import argparse
import gettext
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from vendor import polib


class CatalogError(ValueError):
    """Input is outside the supported, auditable catalog model."""


def key(entry):
    return (entry.msgctxt, entry.msgid)


def identity(k):
    return {"context": k[0], "msgid": k[1]}


def order(k):
    return (k[0] is not None, k[0] or "", k[1])


@dataclass
class Catalog:
    file: str
    entries: dict
    rule: tuple | None


@dataclass
class Domain:
    template: Catalog
    locales: dict


def plural_rule(value):
    if not value:
        return None
    match = re.fullmatch(r'\s*nplurals\s*=\s*(\d+)\s*;\s*plural\s*=\s*([^;]+);?\s*', value)
    if not match or not 1 <= int(match[1]) <= 10:
        raise CatalogError(f"unsupported Plural-Forms: {value}")
    expression = match[2].strip()
    gettext.c2py(expression)  # stdlib syntax and complexity checks
    return int(match[1]), "".join(expression.split())


QUOTED = re.compile(r'(?:(msgctxt|msgid(?:_plural)?|msgstr(?:\[([0-9])\])?)\s+)?"(?:[^"\\]|\\.)*"')


def validate_directives(source):
    """Check structural facts that would be lost after polib builds its dicts."""
    start = None
    plural = False
    translated = False
    next_slot = 0
    for line_no, raw in enumerate(source.splitlines(), 1):
        line = raw.strip()
        historical = line.startswith("#|")
        if historical:
            line = line[2:].lstrip()
        if not line or line.startswith("#"):
            continue
        match = QUOTED.fullmatch(line)
        if not match:
            raise CatalogError(f"line {line_no}: invalid PO directive or quoted string")
        directive, index = match.groups()
        if historical or directive is None:
            continue
        if directive == "msgid":
            if start is not None and not translated:
                raise CatalogError(f"line {start}: msgid has no msgstr")
            start = line_no
            plural, translated, next_slot = False, False, 0
        elif directive == "msgctxt":
            continue
        elif start is None:
            raise CatalogError(f"line {line_no}: {directive} precedes msgid")
        elif directive == "msgid_plural":
            if plural or translated:
                raise CatalogError(f"line {line_no}: unexpected msgid_plural")
            plural = True
        elif index is None:
            if plural or translated:
                raise CatalogError(f"line {line_no}: unexpected singular msgstr")
            translated = True
        else:
            if not plural:
                raise CatalogError(f"line {line_no}: {directive} requires msgid_plural")
            if int(index) != next_slot:
                raise CatalogError(f"line {line_no}: expected msgstr[{next_slot}], found {directive}")
            next_slot += 1
            translated = True
    if start is None:
        raise CatalogError("catalog has no active header or messages")
    if not translated:
        raise CatalogError(f"line {start}: msgid has no msgstr")


def parse(path, root):
    relative = path.relative_to(root).as_posix()
    try:
        encoding = polib.detect_encoding(str(path))
        source = path.read_text(encoding=encoding).lstrip("\ufeff")
        validate_directives(source)
        # polib accepts adjacent entries. A trailing translator comment can hide the
        # last entry in its EOF handling, so append a comment-free sentinel header.
        sentinel = "__locale_fallout_eof_4f00__"
        parsed = polib.pofile(source + '\n\nmsgid "' + sentinel + '"\nmsgstr ""\n', encoding=encoding)
        parsed.pop()
        entries = {}
        rule = plural_rule(parsed.metadata.get("Plural-Forms")) if path.suffix == ".po" else None
        for entry in parsed:
            if entry.obsolete:
                continue
            k = key(entry)
            if k in entries or not entry.msgid:
                raise CatalogError(f"line {entry.linenum}: duplicate or empty active key {k!r}")
            if entry.msgid_plural and path.suffix == ".po":
                slots = sorted(entry.msgstr_plural)
                if rule is None or slots != list(range(rule[0])):
                    raise CatalogError(f"line {entry.linenum}: plural slots {slots} must match Plural-Forms")
            entries[k] = entry
        return Catalog(relative, entries, rule)
    except (OSError, UnicodeError, ValueError, IndexError, KeyError, OverflowError) as e:
        raise CatalogError(f"{path}: {e}") from e


def load(root):
    domains = {}
    used = set()
    for pot in sorted(root.rglob("*.pot")):
        if pot.parent in used or pot.stem in domains:
            raise CatalogError(f"{pot}: require one POT per directory and unique domain names")
        used.add(pot.parent)
        locales = {po.stem: parse(po, root) for po in sorted(pot.parent.glob("*.po"))}
        domains[pot.stem] = Domain(parse(pot, root), locales)
    if not domains:
        raise CatalogError(f"{root}: no *.pot templates")
    for po in sorted(root.rglob("*.po")):
        if po.parent not in used:
            raise CatalogError(f"{po}: PO must be beside its domain POT")
    return domains


def lineage(old, new, po):
    """Resolve current template keys, reserving exact matches before prior claims."""
    result = {}
    claims = defaultdict(list)
    for k, current in new.items():
        if k in old:
            result[k] = (k, "exact", [k])
            continue
        localized = po.entries.get(k) if po else None
        hints = {(e.previous_msgctxt, e.previous_msgid, e.previous_msgid_plural)
                 for e in (current, localized) if e and e.previous_msgid is not None}
        candidates = sorted({(ctx, msgid) for ctx, msgid, _ in hints}, key=order)
        if len(hints) != 1:
            result[k] = (None, "conflicting_previous" if hints else "no_previous", candidates)
            continue
        ctx, msgid, plural = next(iter(hints))
        prior = ctx, msgid
        if prior not in old or (plural and old[prior].msgid_plural != plural):
            result[k] = (None, "previous_not_in_baseline", candidates)
            continue
        claims[prior].append(k)
    for prior, successors in claims.items():
        unique = len(successors) == 1 and prior not in new
        for k in successors:
            result[k] = (prior if unique else None, "previous" if unique else "shared_previous", [prior])
    return result


def status(template, po, slot):
    """Describe output under the documented default msgfmt model."""
    if po is None:
        return "missing_catalog"
    entry = po.entries.get(key(template))
    if not entry:
        return "missing_entry"
    if bool(entry.msgid_plural) != bool(template.msgid_plural):
        raise CatalogError(f"{po.file}: stale singular/plural shape for {key(template)!r}")
    if "fuzzy" in entry.flags:
        return "fuzzy"
    if not template.msgid_plural:
        return "translated" if entry.msgstr else "empty"
    if not entry.msgstr_plural[0]:
        return "first_plural_empty"
    return "translated" if entry.msgstr_plural[slot] else "blank_output"


def location(cat, k):
    entry = cat.entries.get(k) if cat and k else None
    return {"file": cat.file, "line": entry.linenum if entry else None} if cat else None


def source_record(catalog, k):
    if catalog is None or k is None or k not in catalog.entries:
        return None
    entry = catalog.entries[k]
    previous = None
    if any(field is not None for field in
           (entry.previous_msgctxt, entry.previous_msgid, entry.previous_msgid_plural)):
        previous = {"context": entry.previous_msgctxt, "msgid": entry.previous_msgid,
                    "msgid_plural": entry.previous_msgid_plural}
    return {**location(catalog, k), **identity(k), "msgid_plural": entry.msgid_plural or None,
            "previous": previous}


def source_alignment(template, po, k):
    if template is None:
        return "unpaired"
    if po is None:
        return "missing_catalog"
    if k not in po.entries:
        return "missing_entry"
    if template.msgid_plural != po.entries[k].msgid_plural:
        return "plural_mismatch"
    return "aligned"


def classify(now, before):
    if before is None:
        return "unlinked_gap" if now != "translated" else "unlinked_ready"
    if now == "translated":
        return "retained" if before == "translated" else "restored"
    return "regression" if before == "translated" else "debt"


def compare(old_root, new_root):
    old = load(Path(old_root))
    new = load(Path(new_root))
    rows, matrix, removed = [], [], []
    for dom, domain in sorted(old.items()):
        current = new[dom].template.entries if dom in new else {}
        for k in sorted(domain.template.entries.keys() - current.keys(), key=order):
            removed.append({"domain": dom, **identity(k)})
    for dom, domain in sorted(new.items()):
        baseline = old.get(dom)
        old_entries = baseline.template.entries if baseline else {}
        locales = sorted(domain.locales.keys() | (baseline.locales.keys() if baseline else set()))
        if not locales:
            raise CatalogError(f"{dom}: no locale PO files in either snapshot")
        for lang in locales:
            po = domain.locales.get(lang)
            old_po = baseline.locales.get(lang) if baseline else None
            links = lineage(old_entries, domain.template.entries, po)
            counts = Counter()
            for k, entry in sorted(domain.template.entries.items(), key=lambda item: order(item[0])):
                prior, kind, candidates = links[k]
                previous = old_entries.get(prior)
                is_plural = bool(entry.msgid_plural)
                rule = (po.rule if po else None) or (old_po.rule if old_po else None)
                if is_plural and not rule:
                    raise CatalogError(f"{dom}/{lang}: Plural-Forms needed for {k!r}")
                reason = kind
                paired = previous is not None and old_po is not None
                if old_po is None:
                    reason, paired = "no_baseline_catalog", False
                elif previous and is_plural != bool(previous.msgid_plural):
                    reason, paired = "shape_changed", False
                elif paired and is_plural and po and po.rule != old_po.rule:
                    reason, paired = "plural_rule_changed", False
                sources = {
                    "old_pot": source_record(baseline.template if baseline else None, prior),
                    "old_po": source_record(old_po, prior),
                    "new_pot": source_record(domain.template, k),
                    "new_po": source_record(po, k),
                }
                alignment = {
                    "old": source_alignment(previous, old_po, prior),
                    "new": source_alignment(entry, po, k),
                }
                plural_changed = previous.msgid_plural != entry.msgid_plural if previous else None
                for slot in (range(rule[0]) if is_plural else [None]):
                    now = status(entry, po, slot)
                    before = status(previous, old_po, slot) if paired else None
                    outcome = classify(now, before)
                    counts[outcome] += 1
                    stale_compiled = alignment["new"] == "plural_mismatch" and now == "translated"
                    counts["stale_compiled"] += stale_compiled
                    rows.append({"domain": dom, "locale": lang, **identity(k), "plural": entry.msgid_plural or None,
                                 "slot": slot, "old": before, "new": now, "outcome": outcome, "link": reason,
                                 "prior": {**identity(prior), "msgid_plural": previous.msgid_plural or None}
                                 if previous else None,
                                 "candidates": [identity(c) for c in candidates],
                                 "old_po": location(old_po, prior), "new_po": location(po, k),
                                 "pot": location(domain.template, k), "sources": sources,
                                 "alignment": alignment, "template_plural_changed": plural_changed,
                                 "stale_compiled": stale_compiled})
            matrix.append({"domain": dom, "locale": lang, **{k: counts[k] for k in OUTCOMES},
                           "stale_compiled": counts["stale_compiled"]})
    return {"schema": 1, "matrix": matrix, "slots": rows, "removed_template_keys": removed}


OUTCOMES = ("regression", "debt", "unlinked_gap", "restored", "retained", "unlinked_ready")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument("--format", choices=("table", "json"), default="table")
    parser.add_argument("--gate", choices=("regression", "all-gaps", "regression-or-stale", "report"), default="regression")
    args = parser.parse_args(argv)
    try:
        report = compare(args.old, args.new)
    except (CatalogError, OSError) as e:
        print(f"catalog error: {e}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        columns = ("domain", "locale", *OUTCOMES, "stale_compiled")
        print("\t".join(columns))
        for line in report["matrix"]:
            print("\t".join(str(line[c]) for c in columns))
        for row in report["slots"]:
            if row["outcome"] == "regression" or row["stale_compiled"]:
                item = json.dumps([row["context"], row["msgid"], row["slot"]], ensure_ascii=False)
                target = row["new_po"] or row["pot"]
                label = "STALE" if row["stale_compiled"] else "LOSS"
                note = " changed template plural" if row["template_plural_changed"] else ""
                print(f"{label} {row['domain']}/{row['locale']} {target['file']}:{target['line'] or '-'} "
                      f"{item} {row['new']} ({row['link']}){note}")
    if args.gate == "report":
        return 0
    disallowed = {"regression", "debt", "unlinked_gap"} if args.gate == "all-gaps" else {"regression"}
    return int(any(row["outcome"] in disallowed or
                   (args.gate == "regression-or-stale" and row["stale_compiled"])
                   for row in report["slots"]))


if __name__ == "__main__":
    sys.exit(main())
