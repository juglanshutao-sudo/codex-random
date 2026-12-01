#!/usr/bin/env python3
"""Plan and reconstruct one textual unified diff against an explicit source file."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile


def candidates(source, anchor):
    """Return all 1-based starts of the anchor, including overlapping occurrences."""
    if not anchor or len(anchor) > len(source):
        return []
    # prefix[i] is the longest proper prefix ending at anchor[i]. Reuse that
    # suffix instead of scanning the same source lines again after a mismatch.
    prefix = [0] * len(anchor)
    matched = 0
    for i in range(1, len(anchor)):
        while matched and anchor[i] != anchor[matched]:
            matched = prefix[matched - 1]
        if anchor[i] == anchor[matched]:
            matched += 1
        prefix[i] = matched

    starts = []
    matched = 0
    for end, line in enumerate(source, 1):
        while matched and line != anchor[matched]:
            matched = prefix[matched - 1]
        if line == anchor[matched]:
            matched += 1
        if matched == len(anchor):
            starts.append(end - len(anchor) + 1)
            matched = prefix[matched - 1]  # An overlapping occurrence may follow.
    return starts


class PatchError(ValueError):
    pass


@dataclass
class Hunk:
    header: str
    old_start: int
    old: list
    new: list


HEADER = re.compile(rb"@@ -([0-9]+)(?:,([0-9]+))? \+([0-9]+)(?:,([0-9]+))? @@(?:[ \t].*)?")
EOF_MARK = b"\\ No newline at end of file"


def lines(data):
    # Split on LF only. In particular, CR in source payload is significant.
    chunks = data.split(b"\n")
    return [chunk + b"\n" for chunk in chunks[:-1]] + ([chunks[-1]] if chunks[-1] else [])


def syntax(line):
    return line.removesuffix(b"\n").removesuffix(b"\r")


def parse_patch(data):
    rows = lines(data)
    if not data.endswith(b"\n"):
        raise PatchError("truncated patch; every physical patch record needs a newline")
    cursor = 0
    if rows and rows[0].startswith(b"diff --git "):
        cursor += 1
        if cursor < len(rows) and rows[cursor].startswith(b"index "):
            if not re.fullmatch(rb"index [a-f0-9]+\.\.[a-f0-9]+(?: 100(?:644|755))?", syntax(rows[cursor])):
                raise PatchError("unsupported Git index mode or header")
            cursor += 1
    labels = []
    for prefix in (b"--- ", b"+++ "):
        if cursor >= len(rows) or not rows[cursor].startswith(prefix):
            raise PatchError("expected one textual --- / +++ file-header pair")
        label = syntax(rows[cursor])[len(prefix):].split(b"\t", 1)[0]
        if not label or label == b"/dev/null":
            raise PatchError("expected an existing-file label; creation and deletion are unsupported")
        labels.append(label.decode())
        cursor += 1

    hunks = []
    previous_old_end = previous_new_end = 0
    while cursor < len(rows):
        header = syntax(rows[cursor])
        match = HEADER.fullmatch(header)
        if not match:
            raise PatchError(f"patch line {cursor + 1}: expected a hunk header; extra files and metadata are unsupported")
        old_start, old_count, new_start, new_count = [int(n) if n is not None else 1 for n in match.groups()]
        old_pos = old_start - int(old_count > 0)
        new_pos = new_start - int(new_count > 0)
        gap = old_pos - previous_old_end
        if gap < 0 or new_pos - previous_new_end != gap:
            raise PatchError(f"patch line {cursor + 1}: inconsistent or overlapping declared ranges")
        previous_old_end = old_pos + old_count
        previous_new_end = new_pos + new_count
        cursor += 1
        old, new = [], []
        changed = False
        while len(old) < old_count or len(new) < new_count:
            if cursor == len(rows):
                raise PatchError(f"patch line {cursor + 1}: incomplete hunk body")
            record = rows[cursor]
            if record == b"\n":  # GNU diff --suppress-blank-empty, inside a counted body.
                prefix, content = b" ", record
            elif record[:1] in (b" ", b"+", b"-"):
                prefix, content = record[:1], record[1:]
            else:
                raise PatchError(f"patch line {cursor + 1}: invalid hunk body record")
            cursor += 1
            if cursor < len(rows) and syntax(rows[cursor]) == EOF_MARK:
                content = content[:-1]  # Remove LF supplied by diff's physical record.
                cursor += 1
            if prefix != b"+":
                old.append(content)
            if prefix != b"-":
                new.append(content)
            changed |= prefix != b" "
        if len(old) != old_count or len(new) != new_count or not changed:
            raise PatchError("hunk has invalid body counts or no edits")
        for side in (old, new):
            if any(not line.endswith(b"\n") for line in side[:-1]):
                raise PatchError("misplaced no-newline marker inside a hunk")
        if cursor < len(rows) and any(side and not side[-1].endswith(b"\n") for side in (old, new)):
            raise PatchError("additional records after an end-of-file marker")
        hunks.append(Hunk(header.decode(), old_start, old, new))
    if not hunks:
        raise PatchError("patch contains no hunks")
    return labels, hunks


def context_line(source, line_number):
    if line_number < 1 or line_number > len(source):
        return None
    text = source[line_number - 1].removesuffix(b"\n").removesuffix(b"\r").decode()
    return {"line": line_number, "text": text[:80], "truncated": len(text) > 80}


def make_plan(source, hunks):
    diagnostics, problems, edits = [], [], []
    previous_end = 0
    for number, hunk in enumerate(hunks, 1):
        matches = candidates(source, hunk.old)
        status = "unanchored" if not hunk.old else "missing"
        if matches:
            status = "unique" if len(matches) == 1 else "ambiguous"
        row = {"number": number, "header": hunk.header, "declared_old_start": hunk.old_start,
               "old_lines": len(hunk.old), "new_lines": len(hunk.new),
               "status": status, "candidates": matches, "offset": None}
        if status == "ambiguous":
            witnesses = []
            for first in matches[:6]:
                last = first + len(hunk.old) - 1
                witnesses.append({"first_line": first, "last_line": last,
                                  "before": context_line(source, first - 1),
                                  "after": context_line(source, last + 1)})
            row["candidate_context"] = witnesses
            row["context_omitted"] = len(matches) - len(witnesses)
        diagnostics.append(row)
        if status != "unique":
            problems.append(f"hunk {number}: {status}")
            continue
        start = matches[0] - 1
        end = start + len(hunk.old)
        row["offset"] = matches[0] - hunk.old_start
        if start < previous_end:
            problems.append(f"hunk {number}: relocated span overlaps or precedes a previous hunk")
        if hunk.new and not hunk.new[-1].endswith(b"\n") and end != len(source):
            problems.append(f"hunk {number}: the new end-of-file marker falls before a source suffix")
        previous_end = end
        edits.append((start, end, hunk.new))
    if problems:
        return diagnostics, problems, None
    result = []
    cursor = 0
    for start, end, replacement in edits:
        result.extend(source[cursor:start])
        result.extend(replacement)
        cursor = end
    result.extend(source[cursor:])
    return diagnostics, problems, b"".join(result)


def read_text(path):
    # O_NONBLOCK avoids blocking on a FIFO while checking the opened inode.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise PatchError(f"{path}: expected a regular file")
        data = file.read()
    if b"\x00" in data:
        raise PatchError(f"{path}: binary NUL in text input")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PatchError(f"{path}: invalid UTF-8 at byte {exc.start}") from exc
    return data


def publish(data, output):
    # The link creates the destination atomically and fails if the name exists.
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".hunk-compass-") as staged:
        staged.write(data)
        staged.flush()
        os.fsync(staged.fileno())
        try:
            os.link(staged.name, output)
        except FileExistsError as exc:
            raise PatchError(f"output already exists: {output}") from exc


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="current file to examine")
    parser.add_argument("patch", type=Path, help="one unified textual diff")
    parser.add_argument("--output", type=Path, metavar="NEW_FILE", help="publish reconstructed bytes under a new name")
    args = parser.parse_args()
    try:
        source = read_text(args.source)
        patch = read_text(args.patch)
        labels, hunks = parse_patch(patch)
        records, problems, result = make_plan(lines(source), hunks)
        report = {"status": "blocked" if problems else "ready", "source": str(args.source),
                  "source_sha256": digest(source), "patch": str(args.patch), "patch_sha256": digest(patch),
                  "patch_labels": labels, "hunks": records, "problems": problems}
        if result is not None:
            report["result_sha256"] = digest(result)
            if args.output is not None:
                publish(result, args.output)
                report.update(status="written", output=str(args.output))
        code = int(bool(problems))
    except (OSError, ValueError) as exc:
        report = {"status": "error", "message": str(exc)}
        code = 2
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
