"""Strict TSV format, numerical tables, and replayable explanations."""

import hashlib
import json
import re
from dataclasses import dataclass

from ranking import Candidate, compare, contradiction, demote


@dataclass
class Table:
    constraints: list[str]
    groups: dict[str, list[Candidate]]


def label(value, line):
    if not value or value != value.strip() or not value.isprintable():
        raise ValueError(f"line {line}: expected a nonempty, printable label without edge spaces")
    return value


def count(value, where):
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError(f"{where}: expected a nonnegative integer, got {value!r}")
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"{where}: violation count exceeds this Python's integer limit") from None


def parse(source, *, labelled=True):
    lines = re.split(r"\r\n?|\n", source.removeprefix("\ufeff"))
    header = lines[0].split("\t")
    prefix = ["input", "candidate", "winner"] if labelled else ["input", "candidate"]
    offset = len(prefix)
    if header[:offset] != prefix or len(header) <= offset:
        raise ValueError(f"line 1: use tab-separated {', '.join(prefix)}, then one or more constraints")
    names = [label(name, 1) for name in header[offset:]]
    if not labelled and "winner" in names:
        raise ValueError("line 1: remove the winner column from the unlabelled query")
    if len(set(header)) != len(header):
        raise ValueError("line 1: duplicate column name")
    groups = {}
    seen = set()
    for line, raw in enumerate(lines[1:], 2):
        if raw == "":
            continue
        cells = raw.split("\t")
        if len(cells) != len(header):
            raise ValueError(f"line {line}: expected {len(header)} tab-separated cells, got {len(cells)}")
        group, name = (label(value, line) for value in cells[:2])
        if (group, name) in seen:
            raise ValueError(f"line {line}: duplicate candidate {name!r} in {group!r}")
        seen.add((group, name))
        if labelled and cells[2] not in ("1", "0"):
            raise ValueError(f"line {line}: winner must be 1 or 0")
        counts = tuple(count(value, f"line {line}, {key}") for value, key in zip(cells[offset:], names))
        groups.setdefault(group, []).append(Candidate(line, name, counts, labelled and cells[2] == "1"))
    if not groups:
        raise ValueError("no candidates after the header")
    for group, candidates in groups.items():
        if labelled and sum(c.winner for c in candidates) != 1:
            raise ValueError(f"line {candidates[0].line}: input {group!r} needs exactly one winner (1)")
    return Table(names, groups)


def revise(source, group, winner, edits):
    table = parse(source)
    if group not in table.groups:
        raise ValueError(f"unknown input {group!r}")
    by_name = {c.name: c for c in table.groups[group]}
    if winner is not None and winner not in by_name:
        raise ValueError(f"unknown winner {winner!r} for {group!r}")
    if winner is None and not edits:
        raise ValueError("supply --winner or at least one --set CANDIDATE CONSTRAINT COUNT")
    # Preserve every line boundary and untouched cell for offline diffs and line references.
    parts = re.split(r"(\r\n?|\n)", source)
    if winner is not None:
        for candidate in by_name.values():
            index = (candidate.line - 1) * 2
            cells = parts[index].split("\t")
            cells[2] = str(int(candidate.name == winner))
            parts[index] = "\t".join(cells)
    for name, constraint, value in edits:
        if name not in by_name or constraint not in table.constraints:
            raise ValueError(f"unknown candidate or constraint in {(name, constraint)!r}")
        count(value, constraint)
        index = (by_name[name].line - 1) * 2
        cells = parts[index].split("\t")
        cells[3 + table.constraints.index(constraint)] = value
        parts[index] = "\t".join(cells)
    return "".join(parts)


def order_names(table, order):
    return [table.constraints[col] for col in order]


def explain(table):
    rows = compare(table.groups)
    width = len(table.constraints)
    stages, pending = demote(width, rows)
    level_by_row = {row: n for n, (_, covered) in enumerate(stages, 1) for row in covered}
    records = []
    for row in rows:
        n = level_by_row.get(row)
        deciding = [] if n is None else [col for col in stages[n-1][0] if row.signs[col] == "W"]
        records.append({"input": row.group, "winner": row.winner.name, "winner_line": row.winner.line,
                        "rival": row.rival.name, "rival_line": row.rival.line, "signs": row.signs,
                        "level": n, "deciding": order_names(table, deciding)})
    core, repairs = contradiction(width, pending) if pending else ([], [])
    return {
        "status": "conflict" if pending else "ranked",
        "constraints": table.constraints,
        "layers": [order_names(table, layer) for layer, _ in stages],
        "comparisons": records,
        "core": [{"winner_line": row.winner.line, "rival_line": row.rival.line,
                  "order_without_this_pair": order_names(table, order)}
                 for row, order in zip(core, repairs)]
    }


def snapshot(source):
    return {"format": "strata-tableau/1", "sha256": hashlib.sha256(source.encode()).hexdigest(),
            "source_tsv": source, "analysis": explain(parse(source))}


def replay(document):
    if not isinstance(document, dict) or document.get("format") != "strata-tableau/1":
        raise ValueError("unknown snapshot format")
    source = document.get("source_tsv")
    if not isinstance(source, str):
        raise ValueError("snapshot must contain source_tsv text")
    rebuilt = snapshot(source)
    if document.get("sha256") != rebuilt["sha256"]:
        raise ValueError("snapshot source digest mismatch")
    if json.dumps(document, sort_keys=True) != json.dumps(rebuilt, sort_keys=True):
        raise ValueError("snapshot analysis differs from source reconstruction")
    return rebuilt


def render(result):
    conflict = result["status"] == "conflict"
    out = ["CONFLICT · strict ranking impossible" if conflict else "RANKED · strict winners explained"]
    for n, layer in enumerate(result["layers"], 1):
        out.append(f"{'Partial level' if conflict else 'Level'} {n}   " + " | ".join(layer))
    out.extend(["", "W = winner has fewer violations   L = more   = = equal",
                "\t".join(["input", "winner@line", "rival@line", *result["constraints"], "decision"])])
    for row in result["comparisons"]:
        reason = (f"level {row['level']} · " + " | ".join(row["deciding"])
                  if row["level"] else "unexplained")
        out.append("\t".join([row["input"], f"{row['winner']}@{row['winner_line']}",
                              f"{row['rival']}@{row['rival_line']}", *row["signs"], reason]))
    if conflict:
        out.append("\nDeletion-minimal core · orders below cover the remaining core pairs only")
        for pair in result["core"]:
            out.append(f"  lines {pair['winner_line']} vs {pair['rival_line']}"
                       f"   omit this pair → " + " > ".join(pair["order_without_this_pair"]))
    return "\n".join(out)
