#!/usr/bin/env python3
"""Find integer witnesses for gettext plural forms and audit translation slots."""
import argparse
import json
from pathlib import Path
import re
import sys

from plural_rule import MAX_N, Parser, RuleError, value
from po_catalog import CatalogError, entries, rule_line
from coverage_plan import plan

MAX_BYTES = 16 * 1024 * 1024


def issue(code, message, line, severity="error", **details):
    return dict(code=code, severity=severity, line=line, message=message, **details)


def header_rule(header):
    rule_lines = [line for line in header.split("\n") if re.match(r"(?i)^Plural-Forms\s*:", line)]
    if not rule_lines:
        return None
    if len(rule_lines) != 1:
        raise RuleError("multiple Plural-Forms fields")
    terms = rule_lines[0].split(":", 1)[1].strip().split(";")
    if terms and not terms[-1].strip():
        terms.pop()
    fields = {}
    for term in terms:
        key, sep, content = term.partition("=")
        key = key.strip()
        if not sep or key in fields or key not in {"nplurals", "plural"}:
            raise RuleError("expected one nplurals and one plural assignment")
        fields[key] = content.strip()
    if fields.keys() != {"nplurals", "plural"}:
        raise RuleError("expected one nplurals and one plural assignment")
    if not re.fullmatch(r"[0-9]{1,3}", fields["nplurals"]):
        raise RuleError("nplurals must be an integer from 1 to 64")
    count = int(fields["nplurals"])
    if not 1 <= count <= 64:
        raise RuleError("nplurals must be an integer from 1 to 64")
    return count, fields["plural"], Parser(fields["plural"]).parse()


def analyze(tree, count, scan, at, line):
    probes, coverage = plan(tree, scan, at)
    first, failures, results = {}, {}, {}
    for n in probes:
        try:
            index = value(tree, n)
            result = {"index": index}
            if index >= count:
                failures.setdefault("out-of-range", issue("out-of-range", f"rule returned {index}, expected 0..{count-1}",
                                                         line, n=n, index=index))
            else:
                first.setdefault(index, n)
        except RuleError as error:
            result = {"error": str(error)}
            failures.setdefault(str(error), issue("arithmetic", str(error), line, n=n))
        if n in at:
            results[n] = result
    diagnostics = list(failures.values())
    forms = []
    for i in range(count):
        forms.append({"index": i, "witness": first.get(i)})
        if i not in first:
            if coverage["mode"] == "exact-periodic":
                diagnostics.append(issue("unreachable", "no uint64 count selects this index", line, "warning", index=i))
            else:
                diagnostics.append(issue("unobserved", "no witness in tested counts", line, "warning", index=i))
    return coverage, forms, results, diagnostics


def audit(text, name, scan=200, at=(), include_fuzzy=False):
    report = {"file": name, "plural_entries": 0, "fuzzy_skipped": 0, "forms": [],
              "coverage": None, "at": {}, "diagnostics": []}
    problems = report["diagnostics"]
    try:
        catalog = list(entries(text))
    except CatalogError as error:
        problems.append(issue("catalog-syntax", str(error), error.line))
        return report
    headers = [entry for entry in catalog if entry.fields.get("msgid") == "" and "msgctxt" not in entry.fields]
    if len(headers) != 1 or "msgstr" not in headers[0].fields:
        problems.append(issue("header", "expected one header with empty msgid and plain msgstr", 1))
        return report
    header = headers[0]
    line = rule_line(header)
    try:
        rule = header_rule(header.fields["msgstr"])
    except RuleError as error:
        problems.append(issue("rule-syntax", str(error), line))
        return report
    relevant = []
    seen = {}
    for item in catalog:
        if item is header:
            continue
        identity = (item.fields.get("msgctxt"), item.fields["msgid"])
        if identity in seen:
            problems.append(issue("duplicate-entry", f"same context and msgid at line {seen[identity]}", item.lines["msgid"]))
        else:
            seen[identity] = item.lines["msgid"]
        if "msgid_plural" not in item.fields:
            if "msgstr" not in item.fields and not any(isinstance(k, int) for k in item.fields):
                problems.append(issue("missing-msgstr", "singular entry lacks msgstr", item.lines["msgid"]))
            for index in (key for key in item.fields if isinstance(key, int)):
                problems.append(issue("unexpected-index", "indexed msgstr on singular entry", item.lines[index], index=index))
            continue
        if "fuzzy" in item.flags and not include_fuzzy:
            report["fuzzy_skipped"] += 1
            continue
        relevant.append(item)
    report["plural_entries"] = len(relevant)
    if rule is None:
        if relevant:
            problems.append(issue("missing-rule", "plural entries require Plural-Forms in the PO header", line))
        return report
    count, source, tree = rule
    report["rule"] = {"nplurals": count, "plural": source}
    coverage, forms, results, issues = analyze(tree, count, scan, set(at), line)
    report.update(coverage=coverage, forms=forms, at=results)
    problems.extend(issues)
    for item in relevant:
        context = {"msgid": item.fields["msgid"]}
        if "msgctxt" in item.fields:
            context["msgctxt"] = item.fields["msgctxt"]
        if "msgstr" in item.fields:
            problems.append(issue("unexpected-msgstr", "plural entry uses unindexed msgstr", item.lines["msgstr"], **context))
        for index in (key for key in item.fields if isinstance(key, int) and key >= count):
            problems.append(issue("extra", "index exceeds declared forms", item.lines[index], index=index, **context))
        for form in forms:
            index = form["index"]
            if index not in item.fields:
                problems.append(issue("missing", "msgstr index absent", item.lines["msgid_plural"], **form, **context))
            elif not item.fields[index].strip():
                problems.append(issue("empty", "translation is empty or whitespace", item.lines[index], **form, **context))
    return report


def decimal(text, maximum):
    if not re.fullmatch(r"[0-9]{1,20}", text) or int(text) > maximum:
        raise argparse.ArgumentTypeError(f"expected an integer from 0 to {maximum}")
    return int(text)


def render(report):
    print(f"{report['file']} — {report['plural_entries']} plural entries, {report['fuzzy_skipped']} fuzzy skipped")
    coverage = report["coverage"]
    if coverage:
        print(f"  {coverage['mode']} | {coverage['tested']} counts | prefix 0..{coverage['prefix_end']}")
        if coverage["mode"] == "exact-periodic":
            print(f"  periodic from n={coverage['cutover']}, period={coverage['period']}, "
                  f"{coverage['representative_counts']} representatives cover uint64")
        else:
            print(f"  {coverage['reason']}")
    for form in report["forms"]:
        witness = form["witness"]
        print(f"  msgstr[{form['index']}]   " + (f"n={witness}" if witness is not None else "no witness"))
    for n, result in report["at"].items():
        target = "msgstr[" + str(result["index"]) + "]" if "index" in result else result["error"]
        print(f"  at n={n} → {target}")
    for problem in report["diagnostics"]:
        details = {k: v for k, v in problem.items() if k not in {"line", "severity", "code", "message"}}
        print(f"  L{problem['line']} {problem['severity']} {problem['code']}: {problem['message']} "
              + json.dumps(details, ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="UTF-8 .po file")
    parser.add_argument("--at", action="append", type=lambda s: decimal(s, MAX_N), default=[], metavar="N",
                        help="also inspect this count (repeatable)")
    parser.add_argument("--scan", type=lambda s: decimal(s, 100_000), default=200, metavar="LAST",
                        help="sample every integer from 0 through LAST (default 200)")
    parser.add_argument("--include-fuzzy", action="store_true", help="audit draft plural entries as well")
    parser.add_argument("--strict", action="store_true", help="return status 1 for warnings too")
    parser.add_argument("--json", action="store_true", help="write a JSON report to stdout")
    args = parser.parse_args(argv)
    try:
        with args.file.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("input exceeds 16 MiB")
        text = raw.decode("utf-8-sig")
    except (OSError, ValueError) as error:
        print(f"{args.file}: {error}", file=sys.stderr)
        return 2
    report = audit(text, str(args.file), args.scan, args.at, args.include_fuzzy)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        render(report)
    return int(any(args.strict or issue["severity"] == "error" for issue in report["diagnostics"]))


if __name__ == "__main__":
    sys.exit(main())
