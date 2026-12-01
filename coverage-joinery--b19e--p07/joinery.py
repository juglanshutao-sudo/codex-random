#!/usr/bin/env python3
"""Merge LCOV shards and retain the evidence behind each coverage point."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path


class TraceError(ValueError):
    def __init__(self, line, message):
        super().__init__(message)
        self.line = line


def integer(value, positive=False):
    if not re.fullmatch(r"[0-9]+", value) or (positive and int(value) == 0):
        raise ValueError(f"expected {'positive' if positive else 'non-negative'} integer, got {value!r}")
    return int(value)


def unique(mapping, key, value):
    if key in mapping:
        raise ValueError(f"duplicate entry for {key!r}")
    mapping[key] = value


@dataclass
class Section:
    source: str
    test: str
    at: int
    version: str | None = None
    lines: dict = field(default_factory=dict)
    branches: dict = field(default_factory=dict)
    defs: dict = field(default_factory=dict)
    counts: dict = field(default_factory=dict)
    leaders: dict = field(default_factory=dict)
    aliases: dict = field(default_factory=dict)
    summaries: dict = field(default_factory=dict)
    functions: list = field(default_factory=list)


def end_line(start, raw):
    if raw is None:
        return None
    end = integer(raw, positive=True)
    if end < start:
        raise ValueError("function end precedes start")
    return end


def add_field(s, tag, val, at):
    if tag == "VER":
        if s.version is not None or not val:
            raise ValueError("empty or repeated version")
        s.version = val
    elif tag == "DA":
        line, count, *rest = val.split(",")
        if len(rest) > 1 or rest == [""]:
            raise ValueError("invalid line checksum field")
        unique(s.lines, integer(line, True), (integer(count), rest[0] if rest else None, at))
    elif tag == "BRDA":
        line, block, tail = val.split(",", 2)
        branch, count = tail.rsplit(",", 1)
        if not re.fullmatch(r"[ef]?U?[0-9]+", block) or not branch:
            raise ValueError("invalid block or empty branch identifier")
        unique(s.branches, (integer(line, True), block, branch),
               (None if count == "-" else integer(count), at))
    elif tag == "FN":
        raw_line, name = val.split(",", 1)
        start = integer(raw_line, True)
        candidate, comma, tail = name.partition(",")
        end = None
        if comma and re.fullmatch(r"[0-9]+", candidate):
            name, end = tail, end_line(start, candidate)
        if not name:
            raise ValueError("empty function name")
        unique(s.defs, name, (start, end, at))
    elif tag == "FNDA":
        count, name = val.split(",", 1)
        unique(s.counts, name, (integer(count), at))
    elif tag == "FNL":
        index, start, *tail = val.split(",")
        if len(tail) > 1:
            raise ValueError("invalid function leader")
        start = integer(start, True)
        unique(s.leaders, integer(index), (start, end_line(start, tail[0] if tail else None), at))
    elif tag == "FNA":
        index, count, name = val.split(",", 2)
        if not name:
            raise ValueError("empty function alias")
        unique(s.aliases.setdefault(integer(index), {}), name, (integer(count), at))
    elif tag in ("LF", "LH", "BRF", "BRH", "FNF", "FNH"):
        unique(s.summaries, tag, (integer(val), at))
    else:
        raise ValueError(f"unsupported record {tag!r}")


def finalize(s):
    if (s.defs or s.counts) and (s.leaders or s.aliases):
        raise ValueError("mixed function dialects in one source record")
    if s.defs.keys() != s.counts.keys():
        raise ValueError(f"unpaired FN/FNDA for {sorted(s.defs.keys() ^ s.counts.keys())!r}")
    for name, (start, end, at) in s.defs.items():
        s.functions.append((start, end, at, {name: s.counts[name]}))
    if s.leaders.keys() != s.aliases.keys():
        raise ValueError(f"unpaired FNL/FNA for {sorted(s.leaders.keys() ^ s.aliases.keys())!r}")
    for index, (start, end, at) in s.leaders.items():
        s.functions.append((start, end, at, s.aliases[index]))
    actual = {
        "LF": len(s.lines), "LH": sum(v[0] > 0 for v in s.lines.values()),
        "BRF": len(s.branches), "BRH": sum(bool(v[0]) for v in s.branches.values()),
        "FNF": len(s.functions),
        "FNH": sum(any(count > 0 for count, _ in aliases.values()) for _, _, _, aliases in s.functions),
    }
    for key, (value, at) in s.summaries.items():
        if actual[key] != value:
            raise TraceError(at, f"{key} claims {value}, parsed {actual[key]}")


def parse(text):
    sections = []
    current = None
    pending = None
    at = 0
    try:
        for at, row in enumerate(text.splitlines(), 1):
            if not row or row.startswith("#"):
                continue
            tag, sep, val = row.partition(":")
            if row == "end_of_record":
                if current is None:
                    raise ValueError("end_of_record outside a section")
                finalize(current)
                sections.append(current)
                current = None
            elif tag == "TN" and sep and current is None and pending is None:
                pending = val
            elif tag == "SF" and sep and val and current is None:
                current = Section(val, pending or "", at)
                pending = None
            elif current is not None and sep:
                add_field(current, tag, val, at)
            else:
                raise ValueError(f"misplaced or malformed {tag!r}")
        if current is not None or pending is not None or not sections:
            raise ValueError("missing source record or end_of_record")
    except TraceError:
        raise
    except ValueError as exc:
        raise TraceError(at or 1, str(exc)) from exc
    return sections


def prefix_map(value):
    source, sep, dest = value.partition("=")
    if not sep or not source or not dest:
        raise argparse.ArgumentTypeError("use OLD=NEW with two non-empty prefixes")
    return source.rstrip("/") or "/", dest.rstrip("/") or "/"


def mapped(path, rules):
    for src, dst in rules:
        if path == src:
            return dst
        prefix = src.rstrip("/") + "/"
        if path.startswith(prefix):
            return dst.rstrip("/") + "/" + path[len(prefix):]
    return path


def total(obs):
    counts = [o["count"] for o in obs if o["count"] is not None]
    return sum(counts) if counts else None


def counts(source):
    lines, edges, funcs = (source[key] for key in ("lines", "branches", "functions"))
    return {
        "LF": len(lines), "LH": sum(p["count"] > 0 for p in lines),
        "BRF": len(edges), "BRH": sum(bool(p["count"]) for p in edges),
        "FNF": len(funcs), "FNH": sum(any(a["count"] > 0 for a in f["aliases"]) for f in funcs),
    }


def aggregate(path, sections, problems):
    line_data = defaultdict(list)
    edges = defaultdict(list)
    functions = defaultdict(list)
    shape = defaultdict(dict)
    bindings = defaultdict(dict)
    versions = set()
    warnings = []
    missing_ver = []
    for record, s in sections:
        if s.version is None:
            missing_ver.append(record)
        else:
            versions.add(s.version)
        for line, (count, checksum, at) in s.lines.items():
            line_data[line].append(dict(record=record, at=at, count=count, checksum=checksum))
        for (line, block, edge), (count, at) in s.branches.items():
            edges[line, block, edge].append(dict(record=record, at=at, count=count))
            shape[line].setdefault(record, set()).add((block, edge))
        for start, end, at, aliases in s.functions:
            names = tuple(sorted(aliases))
            functions[start, names].append((record, end, at, aliases))
            for name in names:
                bindings[name].setdefault((start, names), []).append(record)

    def issue(code, **details):
        problems.append(dict(code=code, source=path, **details))

    if len(versions) > 1:
        issue("version-conflict", versions={r: s.version for r, s in sections})
    if len(sections) > 1 and missing_ver:
        warnings.append(dict(code="missing-version", records=missing_ver))
    for line, rows in sorted(shape.items()):
        if len({frozenset(v) for v in rows.values()}) > 1:
            issue("branch-layout-conflict", line=line,
                  layouts={r: sorted(ids) for r, ids in rows.items()})
    for name, groups in bindings.items():
        if len(groups) > 1 or any(len(set(rs)) != len(rs) for rs in groups.values()):
            issue("function-identity-conflict", name=name,
                  bindings=[dict(start=start, names=names, records=rs)
                            for (start, names), rs in groups.items()])
    lines = []
    unchecked = defaultdict(list)
    for line, obs in sorted(line_data.items()):
        available = {o["checksum"] for o in obs if o["checksum"] is not None}
        if len(available) > 1:
            issue("checksum-conflict", line=line, observations=obs)
        unknown = [o["record"] for o in obs if o["checksum"] is None]
        if unknown and len(obs) > 1:
            for record in unknown:
                unchecked[record].append(line)
        checksum = next(iter(available)) if len(available) == 1 and not unknown else None
        lines.append(dict(line=line, count=total(obs), checksum=checksum, observations=obs))
    if unchecked:
        warnings.append(dict(code="missing-line-checksums", lines_by_record=dict(unchecked)))
    branches = [dict(line=line, block=block, branch=edge, count=total(obs), observations=obs)
                for (line, block, edge), obs in sorted(edges.items())]
    merged_functions = []
    for (start, names), rows in sorted(functions.items()):
        ends = {end for _, end, _, _ in rows if end is not None}
        declarations = [dict(record=r, end=end, at=at) for r, end, at, _ in rows]
        if len(ends) > 1:
            issue("function-extent-conflict", start=start, names=names, definitions=declarations)
        end = next(iter(ends)) if len(ends) == 1 and all(row[1] is not None for row in rows) else None
        aliases = []
        for name in names:
            obs = [dict(record=r, count=a[name][0], at=a[name][1]) for r, _, _, a in rows]
            aliases.append(dict(name=name, count=total(obs), observations=obs))
        merged_functions.append(dict(start=start, end=end, definitions=declarations, aliases=aliases))
    version = next(iter(versions)) if len(versions) == 1 and not missing_ver else None
    result = dict(source=path, records=[r for r, _ in sections], version=version, warnings=warnings,
                  lines=lines, branches=branches, functions=merged_functions)
    result["summary"] = counts(result)
    return result


def trace(sources):
    for s in sources:
        yield "TN:merged"
        yield "SF:" + s["source"]
        if s["version"] is not None:
            yield "VER:" + s["version"]
        # A singleton name beginning with digits and a comma resembles a legacy
        # end-line field. Keep the modern encoding when a legacy FN is ambiguous.
        modern = any(len(f["aliases"]) > 1 or
                     (f["end"] is None and re.match(r"[0-9]+,", f["aliases"][0]["name"]))
                     for f in s["functions"])
        for index, f in enumerate(s["functions"]):
            span = str(f["start"]) + ("" if f["end"] is None else f",{f['end']}")
            if modern:
                yield f"FNL:{index},{span}"
            for a in f["aliases"]:
                if modern:
                    yield f"FNA:{index},{a['count']},{a['name']}"
                else:
                    yield f"FN:{span},{a['name']}"
                    yield f"FNDA:{a['count']},{a['name']}"
        for p in s["branches"]:
            count = "-" if p["count"] is None else p["count"]
            yield f"BRDA:{p['line']},{p['block']},{p['branch']},{count}"
        for p in s["lines"]:
            suffix = "" if p["checksum"] is None else "," + p["checksum"]
            yield f"DA:{p['line']},{p['count']}{suffix}"
        for k, v in s["summary"].items():
            yield f"{k}:{v}"
        yield "end_of_record"


def merge(files, out, maps):
    if os.path.lexists(out):
        raise ValueError(f"output already exists: {out}; choose a new directory")
    if len({a for a, _ in maps}) != len(maps):
        raise ValueError("each mapping prefix must be unique")
    rules = sorted(maps, key=lambda p: -len(p[0]))
    inputs, records, issues = [], {}, []
    groups = defaultdict(list)
    seen = {}
    for idx, path in enumerate(files, 1):
        entry = dict(id=idx, path=str(path))
        inputs.append(entry)
        try:
            with path.open("rb") as stream:
                stat = os.fstat(stream.fileno())
                fid = stat.st_dev, stat.st_ino
                if fid in seen:
                    issues.append(dict(code="duplicate-input", input=idx, first=seen[fid]))
                    continue
                seen[fid] = idx
                raw = stream.read()
            entry["sha256"] = hashlib.sha256(raw).hexdigest()
            for j, s in enumerate(parse(raw.decode("utf-8-sig")), 1):
                record = f"{idx}.{j}"
                source = mapped(s.source, rules)
                records[record] = dict(input=idx, at=s.at, test=s.test, original_source=s.source,
                                       source=source, version=s.version)
                groups[source].append((record, s))
        except TraceError as exc:
            issues.append(dict(code="invalid-record", input=idx, at=exc.line, message=str(exc)))
        except (OSError, UnicodeError) as exc:
            issues.append(dict(code="unreadable-input", input=idx, message=str(exc)))
    sources = [aggregate(path, group, issues) for path, group in sorted(groups.items())]
    status = "rejected" if issues else "merged"
    audit = dict(format=1, status=status, maps=rules, inputs=inputs, records=records,
                 issues=issues, sources=sources)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        bundle = Path(stage) / "bundle"
        bundle.mkdir()
        if not issues:
            data = ("\n".join(trace(sources)) + "\n").encode()
            audit["output_sha256"] = hashlib.sha256(data).hexdigest()
            (bundle / "merged.info").write_bytes(data)
        (bundle / "audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
        bundle.rename(out)
    if issues:
        for issue in issues:
            print(json.dumps(issue, ensure_ascii=False), file=sys.stderr)
        print(f"Rejected; full audit: {out / 'audit.json'}", file=sys.stderr)
        return 1
    totals = {k: sum(s["summary"][k] for s in sources) for k in ("LH","LF","BRH","BRF","FNH","FNF")}
    n = sum(len(s["warnings"]) for s in sources)
    print(f"{out / 'merged.info'} | lines {totals['LH']}/{totals['LF']} | "
          f"branches {totals['BRH']}/{totals['BRF']} | functions {totals['FNH']}/{totals['FNF']} | "
          f"{n} identity warning(s) in audit.json")
    return 0


def require(condition, message):
    if not condition:
        raise ValueError("invalid audit.json: " + message)


def natural(value, minimum=0):
    return type(value) is int and value >= minimum


def read_audit(bundle):
    """Validate the relationships used for attribution before displaying any results."""
    path = bundle / "audit.json"
    try:
        a = json.loads(path.read_text(encoding="utf-8"))
        require(isinstance(a, dict) and type(a.get("format")) is int and a["format"] == 1,
                "unsupported or missing format")
        if a["status"] == "rejected":
            raise ValueError("merge rejected; inspect issues in audit.json")
        require(a["status"] == "merged" and a["issues"] == [], "inconsistent merge status")
        inputs, records = a["inputs"], a["records"]
        require(isinstance(inputs, list) and inputs, "missing input table")
        for i, entry in enumerate(inputs, 1):
            require(natural(entry["id"], 1) and entry["id"] == i and isinstance(entry["path"], str),
                    f"malformed input {i}")
        require(isinstance(records, dict) and records, "missing source records")
        for key, r in records.items():
            require(natural(r["input"], 1) and r["input"] <= len(inputs), f"{key}: missing input")
            require(natural(r["at"], 1) and isinstance(r["test"], str) and isinstance(r["source"], str),
                    f"{key}: malformed record")

        sources = a["sources"]
        require(isinstance(sources, list) and sources, "missing sources")
        seen_sources = set()
        seen_records = set()
        for s in sources:
            name = s["source"]
            require(isinstance(name, str) and name not in seen_sources, "invalid or duplicate source")
            seen_sources.add(name)
            require(isinstance(s["records"], list), "invalid source record list")
            members = set(s["records"])
            require(members and len(members) == len(s["records"]) and members.isdisjoint(seen_records),
                    f"{name}: empty or repeated source records")
            for key in members:
                require(key in records and records[key]["source"] == name, f"{name}: invalid record {key!r}")
            seen_records.update(members)
            validate_points(s, members)
            require(counts(s) == s["summary"], f"{name}: summary contradicts coverage points")
        require(seen_records == set(records), "records absent from source list")
        return a
    except (KeyError, TypeError, IndexError, json.JSONDecodeError, UnicodeError, RecursionError) as exc:
        raise ValueError(f"invalid audit.json: {exc}") from exc


def validate_points(s, members):
    def observations(p, allow_unknown=False):
        obs = p["observations"]
        require(isinstance(obs, list) and obs, "empty or malformed point observations")
        seen = set()
        for item in obs:
            key = item["record"]
            require(key in members and key not in seen, f"invalid point record {key!r}")
            seen.add(key)
            require(natural(item["at"], 1), "invalid tracefile position")
            n = item["count"]
            require(natural(n) or (allow_unknown and n is None), "invalid observation count")
        n = p["count"]
        require((natural(n) or (allow_unknown and n is None)) and n == total(obs),
                "point count contradicts observations")

    for key in ("lines", "branches", "functions"):
        require(isinstance(s[key], list), f"malformed {key} collection")
    line_ids = set()
    edge_ids = set()
    names = set()
    for p in s["lines"]:
        require(natural(p["line"], 1) and p["line"] not in line_ids, "invalid or duplicate source line")
        line_ids.add(p["line"])
        observations(p)
    for p in s["branches"]:
        require(natural(p["line"], 1) and isinstance(p["block"], str)
                and isinstance(p["branch"], str), "invalid branch identity")
        key = p["line"], p["block"], p["branch"]
        require(key not in edge_ids, "duplicate branch")
        edge_ids.add(key)
        observations(p, allow_unknown=True)
    for f in s["functions"]:
        require(natural(f["start"], 1) and isinstance(f["aliases"], list) and f["aliases"],
                "invalid function group")
        require(isinstance(f["definitions"], list) and f["definitions"], "missing function definition")
        defined = set()
        for definition in f["definitions"]:
            key = definition["record"]
            require(key in members and key not in defined and natural(definition["at"], 1),
                    "invalid function definition record")
            defined.add(key)
        for alias in f["aliases"]:
            name = alias["name"]
            require(isinstance(name, str) and name and name not in names, "invalid or repeated function alias")
            names.add(name)
            observations(alias)
            require({o["record"] for o in alias["observations"]} == defined,
                    "function aliases refer to different definition records")


def explain(bundle, source, line):
    audit = read_audit(bundle)
    s = next((s for s in audit["sources"] if s["source"] == source), None)
    if s is None:
        raise ValueError(f"source absent: {source}")
    points = []
    points.extend(("line", p) for p in s["lines"] if p["line"] == line)
    points.extend((f"branch {p['block']}/{p['branch']}", p) for p in s["branches"] if p["line"] == line)
    points.extend(("function " + a["name"], a) for f in s["functions"] if f["start"] == line for a in f["aliases"])
    if not points:
        raise ValueError("no coverage points reported at this line")
    rows = [f"{source}  line {line}"]
    for label, p in points:
        display = lambda n: "– (not evaluated/reported)" if n is None else str(n)
        rows.append(f"  {label} = {display(p['count'])}")
        for o in p["observations"]:
            r = audit["records"][o["record"]]
            path = audit["inputs"][r["input"] - 1]["path"]
            rows.append(f"    {display(o['count'])}  {path}:{o['at']}  TN={r['test']}")
    print("\n".join(rows))
    return 0


def shard_impact(audit):
    """Compute points that would lose their only positive hit if an input were omitted."""
    groups = ("lines", "branches", "functions")
    covered = dict.fromkeys(groups, 0)
    shards = [dict(input=i["id"], path=i["path"], hit=dict.fromkeys(groups, 0),
                   unique={k: [] for k in groups}) for i in audit["inputs"]]

    def attribute(group, identity, observations):
        witnesses = {audit["records"][o["record"]]["input"] for o in observations if o["count"]}
        if witnesses:
            covered[group] += 1
        for index in witnesses:
            shards[index - 1]["hit"][group] += 1
        if len(witnesses) == 1:
            index, = witnesses
            shards[index - 1]["unique"][group].append(identity)

    for s in audit["sources"]:
        for p in s["lines"]:
            attribute("lines", dict(source=s["source"], line=p["line"]), p["observations"])
        for p in s["branches"]:
            identity = dict(source=s["source"], line=p["line"], block=p["block"], branch=p["branch"])
            attribute("branches", identity, p["observations"])
        for f in s["functions"]:
            identity = dict(source=s["source"], start=f["start"], aliases=[a["name"] for a in f["aliases"]])
            observations = (o for a in f["aliases"] for o in a["observations"])
            attribute("functions", identity, observations)
    return dict(covered=covered, shards=shards)


def impact(bundle, as_json):
    report = shard_impact(read_audit(bundle))
    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    rows = ["input\tlines lost/hit\tbranches lost/hit\tfunctions lost/hit\tpath"]
    for shard in report["shards"]:
        cells = [str(shard["input"])]
        for group in ("lines", "branches", "functions"):
            cells.append(f"{len(shard['unique'][group])}/{shard['hit'][group]}")
        rows.append("\t".join([*cells, shard["path"]]))
    print("\n".join(rows))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    m = commands.add_parser("merge", help="write a new coverage bundle")
    m.add_argument("files", nargs="+", type=Path)
    m.add_argument("--out", type=Path, required=True, help="new directory in an existing parent")
    m.add_argument("--map", action="append", default=[], type=prefix_map, metavar="OLD=NEW",
                   help="rewrite a full source path or directory prefix (longest match)")
    e = commands.add_parser("explain", help="show all observations at one source line")
    e.add_argument("bundle", type=Path)
    e.add_argument("source")
    e.add_argument("line", type=int)
    i = commands.add_parser("impact", help="show which coverage hits depend on a single input")
    i.add_argument("bundle", type=Path)
    i.add_argument("--json", action="store_true", help="include every uniquely hit source point")
    args = parser.parse_args()
    try:
        if args.cmd == "merge":
            return merge(args.files, args.out, args.map)
        if args.cmd == "impact":
            return impact(args.bundle, args.json)
        return explain(args.bundle, args.source, args.line)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"joinery: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
