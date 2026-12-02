"""Audit WebVTT cue timing and export a reviewed set of punctuation repairs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from dataclasses import asdict, dataclass, field

STAMP = r"(?:[0-9]{2,}:)?[0-5][0-9]:[0-5][0-9][.,][0-9]{3}"
TIMING = re.compile(rf"({STAMP})([ \t]*)-->([ \t]*)({STAMP})([ \t][^\r\n]*)?")
STRICT_STAMP = STAMP.replace("[.,]", r"\.")
NOTE_CUE_TIMING = re.compile(rf"{STRICT_STAMP}[ \t]+-->[ \t]+{STRICT_STAMP}(?:[ \t].*)?")
NEWLINE = re.compile(r"(\r\n|\r|\n)")


class InputError(ValueError):
    pass


@dataclass
class Finding:
    line: int
    code: str
    message: str
    cue: str = ""
    severity: str = "error"


@dataclass
class Edit:
    line: int
    before: str
    after: str


@dataclass
class Audit:
    parts: list
    digest: str
    cues: int = 0
    issues: list = field(default_factory=list)
    edits: list = field(default_factory=list)

    def plan(self):
        return {"schema": "cueproof/1", "source_sha256": self.digest,
                "edits": [asdict(e) for e in self.edits]}

    def report(self):
        return {"schema": "cueproof-report/1", "cues": self.cues,
                "repairable_lines": len(self.edits),
                "issues": [asdict(i) for i in self.issues]}


def time_key(stamp):
    # Avoid integer coercion limits, rounding and overflow for long hour fields.
    fields = stamp[:-4].split(":")
    hours = fields[0].lstrip("0") if len(fields) == 3 else ""
    return (len(hours), hours, fields[-2], fields[-1], stamp[-3:])


def blocks(lines, start):
    while start < len(lines):
        if lines[start] == "":
            start += 1
            continue
        end = start + 1
        while end < len(lines) and lines[end] != "":
            end += 1
        yield start, end
        start = end


def check_lane(intervals):
    # Keep the previous interval with the furthest end. It is a witness for
    # any collision, even if a shorter intervening cue has already ended.
    issues = []
    furthest = None
    for begin, row, end, cue in sorted(intervals):
        if furthest is not None and begin < furthest[0]:
            issues.append(Finding(row, "overlap",
                f"Single-lane profile: overlaps the cue on line {furthest[1]}.",
                cue, "warning"))
        if furthest is None or end > furthest[0]:
            furthest = end, row
    return issues


def inspect(raw, single_lane=False):
    try:
        parts = NEWLINE.split(raw.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise InputError(f"Input must be UTF-8 (bad byte at offset {exc.start}).") from exc
    lines = parts[::2]
    first = lines[0].removeprefix("\ufeff")
    if not re.fullmatch(r"WEBVTT(?:[ \t].*)?", first):
        raise InputError("Expected WEBVTT header on line 1.")
    audit = Audit(parts, hashlib.sha256(raw).hexdigest())
    header_end = 1
    while header_end < len(lines) and lines[header_end]:
        if not lines[header_end].startswith("X-TIMESTAMP-MAP="):
            audit.issues.append(Finding(header_end + 1, "separator",
                                "Expected an empty line between the header and cue blocks."))
            break
        header_end += 1
    highest = None
    intervals = []
    for start, end in blocks(lines, header_end):
        tag = lines[start]
        has_id = "-->" not in tag and start + 1 < end and "-->" in lines[start + 1]
        if re.match(r"NOTE(?:[ \t]|$)", tag):
            if not has_id:
                continue
            if not NOTE_CUE_TIMING.fullmatch(lines[start + 1]):
                audit.issues.append(Finding(start + 2, "note-timing",
                    "Arrow after NOTE could be a malformed cue or a comment example. Review by hand.",
                    tag, "warning"))
                continue
        if not has_id and tag.rstrip(" \t") in {"STYLE", "REGION"}:
            continue
        row = start + int(has_id)
        cue = tag if has_id else ""
        line = lines[row]
        location = row + 1
        match = TIMING.fullmatch(line)
        if not match or line.count("-->") != 1:
            audit.issues.append(Finding(location, "timing",
                "Expected mm:ss.mmm or hh:mm:ss.mmm timestamps and a --> separator.", cue))
            continue
        audit.cues += 1
        begin, left, right, finish, settings = match.groups()
        t0, t1 = time_key(begin), time_key(finish)
        if highest is not None and t0 < highest:
            audit.issues.append(Finding(location, "out-of-order",
                                       "Start precedes an earlier cue's start.", cue))
        highest = max(highest, t0) if highest is not None else t0
        if t1 <= t0:
            audit.issues.append(Finding(location, "duration", "End must be later than start.", cue))
        elif single_lane:
            intervals.append((t0, location, t1, cue))
        repaired = (begin.replace(",", ".") + (left or " ") + "-->" +
                    (right or " ") + finish.replace(",", ".") + (settings or ""))
        if repaired != line:
            audit.edits.append(Edit(location, line, repaired))
            audit.issues.append(Finding(location, "punctuation",
                "Review the decimal separator or missing space around the arrow.", cue))
        for index in range(row + 1, end):
            if "-->" in lines[index]:
                audit.issues.append(Finding(index + 1, "separator",
                    "Arrow inside cue payload. Check for a missing blank line.", cue))
    if single_lane:
        audit.issues.extend(check_lane(intervals))
        audit.issues.sort(key=lambda i: i.line)
    return audit


def json_text(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def write_new(path, data):
    # Publish a complete file with an exclusive link. A concurrent writer or
    # symlink at path is never replaced. The temporary lives on the same volume.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".cueproof-", delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.link(temp, path)
    except FileExistsError as exc:
        raise InputError(f"Output already exists: {path}") from exc
    finally:
        temp.unlink(missing_ok=True)


def apply_review(audit, plan, output, selected):
    # Compare types as well as values (in Python, 1 == True).
    if json.dumps(plan, sort_keys=True) != json.dumps(audit.plan(), sort_keys=True):
        raise InputError("Review does not match the current input and generated edits. Generate a fresh plan.")
    by_line = {e.line: e for e in audit.edits}
    chosen = set(selected) if selected else set(by_line)
    if chosen.difference(by_line):
        raise InputError("Selected line does not have a reviewed edit.")
    parts = audit.parts.copy()
    for num in chosen:
        parts[2 * (num - 1)] = by_line[num].after
    write_new(output, "".join(parts).encode("utf-8"))
    return len(chosen)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="List time-line findings (exit 1 when present).")
    check.add_argument("source", type=Path)
    check.add_argument("--json", action="store_true", help="Print a machine-readable report.")
    check.add_argument("--single-lane", action="store_true",
                       help="Warn about overlapping cues in a single-lane delivery profile.")
    plan = commands.add_parser("plan", help="Show the before/after timing lines and source digest.")
    plan.add_argument("source", type=Path)
    plan.add_argument("-o", "--output", type=Path, help="Write the plan to a new file.")
    apply = commands.add_parser("apply", help="Apply reviewed edits and create a new VTT file.")
    apply.add_argument("source", type=Path)
    apply.add_argument("plan", type=Path)
    apply.add_argument("-o", "--output", type=Path, required=True)
    apply.add_argument("--line", type=int, action="append", help="Apply only this line (repeatable).")
    args = parser.parse_args(argv)
    try:
        audit = inspect(args.source.read_bytes(), getattr(args, 'single_lane', False))
        if args.command == "check":
            if args.json:
                sys.stdout.write(json_text(audit.report()))
            else:
                for issue in audit.issues:
                    ident = f" [{json.dumps(issue.cue, ensure_ascii=False)}]" if issue.cue else ""
                    print(f"{issue.line}: {issue.severity} {issue.code}{ident}: {issue.message}")
                print(f"{audit.cues} timed cues, {len(audit.issues)} findings, "
                      f"{len(audit.edits)} repairable lines.")
            return int(bool(audit.issues))
        if args.command == "plan":
            content = json_text(audit.plan())
            if args.output is None:
                sys.stdout.write(content)
            else:
                write_new(args.output, content.encode("utf-8"))
            return 0
        reviewed = json.loads(args.plan.read_text(encoding="utf-8"))
        count = apply_review(audit, reviewed, args.output, args.line)
        print(f"Created {args.output} with {count} reviewed line edits.")
        return 0
    except (OSError, ValueError) as exc:
        print(f"cueproof: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
