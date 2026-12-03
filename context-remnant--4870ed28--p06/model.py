"""Interpret file-level statement evidence from coverage.py JSON."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path


class ReportError(ValueError):
    """An input cannot establish the requested coverage conclusion."""


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ReportError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def line_set(report, key, minimum=1):
    values = report.get(key)
    if not isinstance(values, list) or any(type(n) is not int or n < minimum for n in values):
        raise ReportError(f"{key} must contain line numbers >= {minimum}")
    if len(values) != len(set(values)):
        raise ReportError(f"{key} contains duplicate line numbers")
    return set(values)


def parse_file(record, parser=None):
    if not isinstance(record, dict):
        raise ReportError("file record must be an object")
    executed = line_set(record, "executed_lines", 0) - {0}
    missing = line_set(record, "missing_lines")
    excluded = line_set(record, "excluded_lines")
    counts = record.get("summary")
    if not isinstance(counts, dict):
        raise ReportError("missing file summary")
    for key in ("num_statements", "covered_lines", "missing_lines", "excluded_lines"):
        if type(counts.get(key)) is not int or counts[key] < 0:
            raise ReportError(f"invalid summary.{key}")
    if missing & (excluded | executed):
        raise ReportError("missing lines overlap executed or excluded lines")
    if (len(missing) != counts["missing_lines"] or len(excluded) != counts["excluded_lines"]
            or counts["num_statements"] != len(missing) + counts["covered_lines"]):
        raise ReportError("summary contradicts statement or exclusion counts")
    raw = record.get("contexts")
    if not isinstance(raw, dict):
        raise ReportError("missing contexts map; regenerate with coverage json --show-contexts")
    labels = set()
    measured = {}
    for key, values in raw.items():
        if (not key.isascii() or not key.isdigit() or len(key) > 12
                or (len(key) > 1 and key.startswith("0"))):
            raise ReportError(f"invalid contexts line number {key!r}")
        if not isinstance(values, list) or not values or not all(isinstance(v, str) for v in values):
            raise ReportError(f"line {key} needs a nonempty array of context strings")
        labels.update(values)
        measured[int(key)] = set(values)
    if parser is not None:
        last_line = len(parser.text.splitlines())
        if max(executed | missing | excluded | measured.keys(), default=0) > last_line:
            raise ReportError("report refers to a line beyond the end of the pinned source file")
        statements = parser.statements - excluded
        covered = statements & executed
        if (len(statements) != counts["num_statements"] or missing != statements - covered
                or len(covered) != counts["covered_lines"]):
            raise ReportError("source statement set disagrees with coverage.py report summary")
        # coverage.py normalizes executed_lines, but contexts_by_lineno retains physical lines.
        normalized = defaultdict(set)
        physical_evidence = defaultdict(dict)
        for physical, names in sorted(measured.items()):
            logical = parser.first_line(physical)
            normalized[logical].update(names)
            if logical in statements:
                physical_evidence[logical][physical] = sorted(names)
        if normalized.keys() - {0} != executed:
            raise ReportError("normalized context lines disagree with executed_lines")
        return statements, excluded, {n: normalized[n] for n in covered}, labels, physical_evidence
    covered = executed - excluded
    if counts["num_statements"] == 0:
        covered = set()
    if len(covered) != counts["covered_lines"] or set(measured) - executed - excluded - {0}:
        raise ReportError("physical context lines differ from reportable statements; "
                          "supply --source-root and its capture-time source lock")
    if covered - measured.keys():
        raise ReportError(f"covered lines without witnesses: {sorted(covered - measured.keys())}")
    return covered | missing, excluded, {n: measured[n] for n in covered}, labels, {}


@dataclass
class FileEvidence:
    statements: set
    excluded: set
    reports: list = field(default_factory=list)
    witnesses: dict = field(default_factory=lambda: defaultdict(lambda: defaultdict(list)))
    physical: dict = field(default_factory=lambda: defaultdict(dict))


@dataclass
class Inputs:
    files: dict = field(default_factory=dict)
    labels: set = field(default_factory=set)
    reports: list = field(default_factory=list)


def read_inputs(paths, mapper=None):
    data = Inputs()
    for index, path in enumerate(paths, 1):
        report_id = f"R{index}"
        try:
            content = Path(path).read_bytes()
            report = json.loads(content, object_pairs_hook=unique_keys)
            if not isinstance(report, dict) or not isinstance(report.get("meta"), dict):
                raise ReportError("missing coverage.py metadata")
            meta = report["meta"]
            if meta.get("show_contexts") is not True:
                raise ReportError("regenerate using coverage json --show-contexts")
            files = report.get("files")
            if not isinstance(files, dict):
                raise ReportError("files must be an object")
            data.reports.append({"id": report_id, "path": str(path), "version": meta.get("version"),
                                 "sha256": hashlib.sha256(content).hexdigest()})
            checksums = {}
            if mapper is not None:
                info = data.reports[-1]
                checksums = mapper.evidence(info["sha256"], info["version"], files)
                info["source_lock_sha256"] = mapper.lock_digest
                info["source_sha256"] = checksums
            for filename, record in files.items():
                if not filename:
                    raise ReportError("empty source filename")
                try:
                    parser = mapper.parser(filename, checksums[filename]) if mapper is not None else None
                    statements, excluded, witnesses, labels, physical = parse_file(record, parser)
                except ReportError as exc:
                    raise ReportError(f"{filename!r}: {exc}") from exc
                data.labels.update(labels)
                entry = data.files.setdefault(filename, FileEvidence(statements, excluded))
                if (entry.statements, entry.excluded) != (statements, excluded):
                    raise ReportError(f"{filename!r}: incompatible statement or exclusion sets; "
                                      "use reports from the same revision and configuration")
                entry.reports.append(report_id)
                for n, raw in physical.items():
                    entry.physical[n][report_id] = raw
                for n, line_labels in witnesses.items():
                    for label in line_labels:
                        entry.witnesses[n][label].append(report_id)
        except (ReportError, OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ReportError(f"{str(path)!r}: {exc}") from exc
    return data


def selection(known, contexts, tests):
    selected = set(contexts)
    for label in contexts:
        if label not in known:
            raise ReportError(f"unknown context {label!r}; run 'list' to inspect exact labels")
    for node in tests:
        phases = {node + "|" + phase for phase in ("setup", "run", "teardown")}
        matched = phases & known
        if not matched:
            raise ReportError(f"no pytest phases found for {node!r}; run 'list' for full labels")
        selected.update(matched)
    return selected


def inventory(data):
    counts = Counter()
    for file in data.files.values():
        for line in file.witnesses.values():
            counts.update(line.keys())
    return [{"name": name, "statements": counts[name]} for name in sorted(data.labels)]


def impact(data, selected):
    files = {}
    totals = dict(lost=0, surviving=0, never=0)
    report_ids = [item["id"] for item in data.reports]
    for name, file in sorted(data.files.items()):
        lines = []
        counts = dict.fromkeys(totals, 0)
        for n in sorted(file.statements):
            witnesses = file.witnesses.get(n, {})
            removed = {ctx: witnesses[ctx] for ctx in sorted(witnesses.keys() & selected)}
            remaining = {ctx: witnesses[ctx] for ctx in sorted(witnesses.keys() - selected)}
            state = "surviving" if remaining else "lost" if removed else "never"
            counts[state] += 1
            row = {"line": n, "state": state, "removed": removed, "remaining": remaining}
            if n in file.physical:
                row["physical_contexts"] = file.physical[n]
            lines.append(row)
        for state, count in counts.items():
            totals[state] += count
        files[name] = {"measured_in": file.reports,
                       "absent_from": [x for x in report_ids if x not in file.reports],
                       "excluded": sorted(file.excluded), "counts": counts, "lines": lines}
    return {"schema": "context-remnant/1", "reports": data.reports,
            "removed_contexts": sorted(selected), "totals": totals, "files": files}
