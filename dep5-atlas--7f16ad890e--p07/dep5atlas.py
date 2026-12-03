"""Trace file declarations in machine-readable Debian copyright files."""
import argparse
import fnmatch
import json
import os
import re
import stat
import sys
from dataclasses import dataclass
from pathlib import Path


def compile_pattern(pattern):
    """Translate DEP-5 syntax to fnmatch syntax before compiling."""
    chars = iter(pattern)
    translated = []
    for char in chars:
        if char == "\\":
            literal = next(chars, None)
            if literal not in ("\\", "*", "?"):
                raise ValueError(f"invalid DEP-5 escape in {pattern!r}")
            translated.append({"*": "[*]", "?": "[?]", "\\": "\\"}[literal])
        elif char == "[":
            translated.append("[[]")
        else:
            translated.append(char)
    return re.compile(fnmatch.translate("".join(translated)))


FORMAT = "www.debian.org/doc/packaging-manuals/copyright-format/1.0/"
FIELD = re.compile(r"([!-9;-~]+):(.*)")


@dataclass
class Rule:
    id: int
    line: int
    patterns: tuple
    compiled: tuple
    copyright: str
    license: str

    def hits(self, path):
        return [p for p, rx in zip(self.patterns, self.compiled) if rx.fullmatch(path)]

    def describe(self):
        return {"id": self.id, "line": self.line, "patterns": list(self.patterns),
                "copyright": self.copyright, "license": self.license}


def paragraphs(document):
    fields = {}
    first = None
    field = None
    for line, raw in enumerate(document.split("\n"), 1):
        raw = raw.removesuffix("\r")
        if not raw.strip(" \t"):
            if fields:
                yield first, fields
            fields, first, field = {}, None, None
            continue
        if raw.startswith("#"):
            continue
        if raw.startswith((" ", "\t")) and field:
            fields[field].append(raw[1:].rstrip(" \t"))
            continue
        result = FIELD.fullmatch(raw)
        if not result:
            raise ValueError(f"line {line}: expected a field or indented continuation")
        field = result[1].lower()
        if field in fields:
            raise ValueError(f"line {line}: duplicate {result[1]} field")
        fields[field] = [result[2].strip(" \t")]
        if first is None:
            first = line
    if fields:
        yield first, fields


def parse(document):
    stanzas = iter(paragraphs(document))
    line, head = next(stanzas, (1, {}))
    if head.get("format") not in (["http://" + FORMAT], ["https://" + FORMAT]):
        raise ValueError(f"line {line}: expected copyright-format 1.0 Format header")
    if "files" in head:
        raise ValueError(f"line {line}: header and Files stanza require a blank line")
    rules = []
    for line, fields in stanzas:
        if "files" not in fields:
            if fields.get("license", [""])[0]:
                continue
            raise ValueError(f"line {line}: expected Files or stand-alone License stanza")
        patterns = tuple(re.findall(r"[^ \t\n]+", "\n".join(fields["files"])))
        owner = "\n".join(s.strip() for s in fields.get("copyright", [])).strip()
        license_name = fields.get("license", [""])[0]
        if not (patterns and owner and license_name):
            raise ValueError(f"line {line}: Files, Copyright and License synopsis are required")
        try:
            compiled = tuple(map(compile_pattern, patterns))
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from exc
        rules.append(Rule(len(rules) + 1, line, patterns, compiled, owner, license_name))
    if not rules:
        raise ValueError("document contains no Files stanza")
    return rules


def source_paths(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"source root is not a directory: {root}")
    paths = []

    def visit(directory):
        with os.scandir(directory) as entries:
            for entry in entries:
                if entry.name == ".git":
                    continue
                mode = entry.stat(follow_symlinks=False).st_mode
                if stat.S_ISDIR(mode):
                    visit(entry.path)
                elif stat.S_ISLNK(mode) or stat.S_ISREG(mode):
                    paths.append(Path(entry.path).relative_to(root).as_posix())
                else:
                    raise ValueError(f"unexpected special file: {entry.path}")
    visit(root)
    return sorted(paths)


def trace(path, rules):
    chain = []
    for rule in rules:
        matched = rule.hits(path)
        if matched:
            chain.append({"id": rule.id, "line": rule.line, "matched": matched})
    winner = rules[chain[-1]["id"] - 1].describe() if chain else None
    return {"path": path, "winner": winner, "chain": chain}


def audit(paths, rules):
    counts = [dict(matched=0, wins=0) for _ in rules]
    rows = []
    uncovered = 0
    for path in paths:
        row = trace(path, rules)
        for hit in row["chain"]:
            counts[hit["id"] - 1]["matched"] += 1
        if row["winner"]:
            counts[row["winner"]["id"] - 1]["wins"] += 1
        else:
            uncovered += 1
        rows.append(row)
    summary = []
    for rule, count in zip(rules, counts):
        state = "unmatched" if not count["matched"] else "shadowed" if not count["wins"] else "active"
        summary.append({**rule.describe(), **count, "state": state})
    return {"type": "audit", "total": len(rows), "uncovered": uncovered, "rules": summary, "paths": rows}


def pattern_impact(paths, rules, rule_number, pattern_number):
    """Explain what would change if this one occurrence of a glob were removed."""
    if not 1 <= rule_number <= len(rules):
        raise ValueError("rule number outside declaration")
    target = rules[rule_number - 1]
    if not 1 <= pattern_number <= len(target.patterns):
        raise ValueError("pattern number outside Files paragraph")
    pattern = target.patterns[pattern_number - 1]
    remaining = list(target.patterns)
    del remaining[pattern_number - 1]
    rows = []
    counts = dict(later_winner=0, same_paragraph=0, reassigned=0, uncovered=0)
    for path in paths:
        if not target.compiled[pattern_number - 1].fullmatch(path):
            continue
        row = trace(path, rules)
        previous = row["winner"]
        if previous["id"] != rule_number:
            outcome, following = "later_winner", previous
        elif len(row["chain"][-1]["matched"]) > 1:
            outcome, following = "same_paragraph", dict(previous, patterns=remaining)
        elif len(row["chain"]) > 1:
            predecessor = row["chain"][-2]["id"]
            outcome, following = "reassigned", rules[predecessor - 1].describe()
        else:
            outcome, following = "uncovered", None
        counts[outcome] += 1
        rows.append(dict(path=path, outcome=outcome, before=previous, after=following))
    return dict(type="impact", source=target.describe(), pattern_number=pattern_number,
                pattern=pattern, matched=len(rows), counts=counts, paths=rows)


def compare(paths, before, after):
    changes = []
    for path in paths:
        old, new = trace(path, before), trace(path, after)
        left, right = old["winner"], new["winner"]
        reasons = []
        if left and right:
            for field in ("license", "copyright"):
                if left[field] != right[field]:
                    reasons.append(field)
            if set(left["patterns"]) != set(right["patterns"]):
                reasons.append("rule")
        elif left:
            reasons.append("coverage-lost")
        elif right:
            reasons.append("coverage-gained")
        if reasons:
            changes.append({"path": path, "reasons": reasons, "before": old, "after": new})
    return {"type": "diff", "total": len(paths), "unchanged": len(paths)-len(changes), "changes": changes}


def safe(value):
    return json.dumps(value, ensure_ascii=False) if not value.isprintable() else value


def rule_label(rule):
    return f"F{rule['id']}@L{rule['line']}"


def render_trace(row):
    if row["winner"] is None:
        return [f"  {safe(row['path'])}  — UNCOVERED"]
    lines = [f"  {safe(row['path'])}"]
    for i, hit in enumerate(row["chain"]):
        role = "wins" if i == len(row["chain"]) - 1 else "overridden"
        lines.append(f"    {rule_label(hit):12} {role:10} {' '.join(map(safe, hit['matched']))}")
    rule = row["winner"]
    lines.append(f"    License     {safe(rule['license'])}")
    lines.extend("    Copyright   " + safe(s) for s in rule["copyright"].split("\n"))
    return lines


def as_text(report):
    if report["type"] == "impact":
        lines = [f"{rule_label(report['source'])} glob {report['pattern_number']}: {safe(report['pattern'])}",
                 f"{report['matched']} matched · " + ", ".join(f"{k}={v}" for k, v in report["counts"].items())]
        for row in report["paths"]:
            after = rule_label(row["after"]) if row["after"] else "UNCOVERED"
            lines.append(f"  {safe(row['path'])}  {rule_label(row['before'])} → {after} ({row['outcome']})")
        return "\n".join(lines)
    if report["type"] == "explain":
        return "\n".join(s for row in report["paths"] for s in render_trace(row))
    if report["type"] == "diff":
        lines = [f"{report['total']} paths · {len(report['changes'])} changed · {report['unchanged']} unchanged"]
        for change in report["changes"]:
            lines += ["", f"{safe(change['path'])}  [{', '.join(change['reasons'])}]",
                      "BEFORE", *render_trace(change["before"]), "AFTER", *render_trace(change["after"])]
    else:
        lines = [f"{report['total']} paths · {report['uncovered']} uncovered",
                 "RULE         MATCH  WIN  STATUS     FILES"]
        for rule in report["rules"]:
            lines.append(f"{rule_label(rule):12} {rule['matched']:5} {rule['wins']:4}  "
                         f"{rule['state']:10} {' '.join(map(safe, rule['patterns']))}")
        lines += ["", "PATH TRACES"]
        for row in report["paths"]:
            lines.extend(render_trace(row))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode, description in (("audit", "audit an unpacked source tree"),
                              ("explain", "trace named source-relative paths"),
                              ("diff", "compare two declarations on the same source tree"),
                              ("impact", "explain removing one Files glob on this tree")):
        cmd = modes.add_parser(mode, help=description)
        if mode != "explain":
            cmd.add_argument("root", type=Path, help="unpacked source root")
        cmd.add_argument("copyright", type=Path, help="DEP-5 copyright declaration")
        if mode == "explain":
            cmd.add_argument("paths", nargs="+", help="source-relative paths; existence is not checked")
        if mode == "impact":
            cmd.add_argument("--rule", required=True, type=int, help="one-based Files paragraph number")
            cmd.add_argument("--pattern", required=True, type=int, help="one-based pattern occurrence")
        if mode == "diff":
            cmd.add_argument("after", type=Path, help="proposed declaration")
        cmd.add_argument("--json", action="store_true", help="write a deterministic JSON report to stdout")
    args = parser.parse_args(argv)
    try:
        rules = parse(args.copyright.read_text(encoding="utf-8"))
        if args.mode == "explain":
            for p in args.paths:
                if any(s in ("", ".", "..") for s in p.split("/")) or "\0" in p:
                    raise ValueError(f"expected a normalized, source-relative path: {p!r}")
            report = {"type": "explain", "paths": [trace(p, rules) for p in args.paths]}
        else:
            paths = source_paths(args.root)
            if args.mode == "impact":
                report = pattern_impact(paths, rules, args.rule, args.pattern)
            elif args.mode == "diff":
                after = parse(args.after.read_text(encoding="utf-8"))
                report = compare(paths, rules, after)
            else:
                report = audit(paths, rules)
        print(json.dumps(report, indent=2, ensure_ascii=True) if args.json else as_text(report))
    except (OSError, ValueError) as exc:
        print(f"dep5atlas: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
