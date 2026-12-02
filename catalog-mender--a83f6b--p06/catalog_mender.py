#!/usr/bin/env python3
"""Refresh a translated gettext file or audit its release worklist."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from po_format import CatalogError, metadata, read_entries, serialize
from reconcile import reconcile


def locale_data(path, extra=()):
    header, *entries = read_entries(path)
    count = metadata(header, path)
    if count is None and any(e.plural is not None and not e.obsolete for e in (*entries, *extra)):
        raise CatalogError(f"{path}: plural messages require Plural-Forms with nplurals")
    return header, entries, count or 1


def inspect_catalog(path):
    header, entries, count = locale_data(path)
    items = []
    obsolete = sum(e.obsolete for e in entries)
    for entry in [header, *entries]:
        if entry.obsolete:
            continue
        issues = []
        if "fuzzy" in entry.flags:
            issues.append("fuzzy")
        slots = range(count if entry.plural is not None else 1)
        missing = [idx for idx in slots if not entry.translations.get(idx, "")]
        extra = sorted(entry.translations.keys() - set(slots))
        if missing:
            issues.append("untranslated" if len(missing) == len(slots) else "incomplete-plural")
        if extra:
            issues.append("unexpected-plural-index")
        if issues:
            items.append(dict(line=entry.line, context=entry.context, msgid=entry.msgid,
                              msgid_plural=entry.plural, issues=issues, missing=missing, extra=extra,
                              references=[s[2:].strip() for s in entry.comments if s.startswith("#:")]))
    active = len(entries) - obsolete
    blocked = sum(item["msgid"] != "" or item["context"] is not None for item in items)
    return dict(schema_version=1, summary=dict(active=active, ready=active-blocked, blocked=blocked,
                                               obsolete=obsolete), items=items)


def atomic_write(path, content):
    staging = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=path.parent, prefix="." + path.name + ".",
                                         delete=False) as stream:
            staging = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(staging, path)
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)


def refresh(template, locale, output, suggest_archived=False):
    for original in (template, locale):
        if output.resolve() == original.resolve() or (output.exists() and output.samefile(original)):
            raise CatalogError("output must differ from both inputs")
    source_header, *source_entries = read_entries(template)
    metadata(source_header, template, template=True)
    header, entries, count = locale_data(locale, source_entries)
    merged, counts = reconcile(source_entries, entries, count, suggest_archived)
    atomic_write(output, serialize([header, *merged]))
    return counts


def history(path, msgid=None, context=None):
    _, entries, _ = locale_data(path)
    rows = []
    for entry in entries:
        if not entry.obsolete or (msgid is not None and entry.msgid != msgid):
            continue
        if context is not None and entry.context != context:
            continue
        rows.append(dict(line=entry.line, context=entry.context, msgid=entry.msgid,
                         msgid_plural=entry.plural, translations=entry.translations,
                         comments=entry.comments, flags=entry.flags))
    return dict(schema_version=1, archives=rows)


def display_history(report):
    print(f"{len(report['archives'])} archived messages")
    for row in report["archives"]:
        label = json.dumps([row['context'], row['msgid'], row['msgid_plural']], ensure_ascii=False)
        print(f"  line {row['line']}  {label}")
        for idx, value in row["translations"].items():
            print(f"    msgstr[{idx}] = " + json.dumps(value, ensure_ascii=False))
        for comment in row["comments"]:
            print("    " + comment)
        if row["flags"]:
            print("    #, " + ", ".join(row["flags"]))


def display(report):
    stats = report["summary"]
    print(f"{stats['ready']}/{stats['active']} active messages ready; {stats['obsolete']} archived")
    for item in report["items"]:
        label = json.dumps(item["msgid"], ensure_ascii=False)
        if item["context"] is not None:
            label = f"[{item['context']}] {label}"
        print(f"  line {item['line']}  {label}  {', '.join(item['issues'])}")
        if item["msgid_plural"] is not None:
            print(f"    plural: {item['msgid_plural']}")
            for key in ("missing", "extra"):
                if item[key]:
                    print(f"    {key}: " + ", ".join(f"msgstr[{i}]" for i in item[key]))
        if item["references"]:
            print("    " + " · ".join(item["references"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    update = subs.add_parser("refresh", help="write an updated PO with exact-match carryover")
    update.add_argument("template", type=Path, help="new source POT")
    update.add_argument("locale", type=Path, help="existing translated PO")
    update.add_argument("-o", "--output", type=Path, required=True, help="separate output PO")
    update.add_argument("--suggest-archived", action="store_true",
                        help="offer a unique, complete, exact historical translation as fuzzy")
    archives = subs.add_parser("history", help="read original archived identities and translations")
    archives.add_argument("locale", type=Path)
    archives.add_argument("--msgid", help="filter by exact singular source string")
    archives.add_argument("--context", help="filter by exact context")
    archives.add_argument("--json", action="store_true", help="emit machine-readable history")
    check = subs.add_parser("audit", help="list release-review entries without editing the PO")
    check.add_argument("locale", type=Path)
    check.add_argument("--json", action="store_true", help="emit a machine-readable worklist")
    args = parser.parse_args(argv)
    try:
        if args.action == "refresh":
            counts = refresh(args.template, args.locale, args.output, args.suggest_archived)
            print(f"{args.output}: {counts['matched']} matched, {counts['new']} new, "
                  f"{counts['retired']} newly archived")
            if args.suggest_archived:
                print(f"{counts['suggested']} offered for human review, "
                      f"{counts['ambiguous']} ambiguous historical matches left empty")
            return 0
        if args.action == "history":
            report = history(args.locale, args.msgid, args.context)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                display_history(report)
            return 0
        report = inspect_catalog(args.locale)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            display(report)
        return 1 if report["items"] else 0
    except (CatalogError, OSError, ValueError) as exc:
        print(f"catalog-mender: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
