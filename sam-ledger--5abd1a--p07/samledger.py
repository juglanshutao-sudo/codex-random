"""Audit the coordinates and aligned-base coverage of plain-text SAM records."""
import argparse
from collections import Counter, defaultdict
from contextlib import nullcontext
import json
import re
import sys


CIGAR = re.compile(r"([0-9]+)([MIDNSHP=X])")
MAX_POS = 2**31 - 1
DEFAULT_EXCLUDE = 0x100 | 0x200 | 0x400


class AuditError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def unsigned(value, maximum, name):
    if not re.fullmatch(r"[0-9]+", value) or len(value.lstrip("0")) > len(str(maximum)):
        raise AuditError("bad_" + name, f"{name} must be between 0 and {maximum}")
    number = int(value.lstrip("0") or "0")
    if number > maximum:
        raise AuditError("bad_" + name, f"{name} must be between 0 and {maximum}")
    return number


def parse_cigar(cigar, start0):
    tokens = []
    offset = 0
    for match in CIGAR.finditer(cigar):
        if match.start() != offset:
            break
        digits, op = match.groups()
        tokens.append((unsigned(digits, MAX_POS, "operation_length"), op))
        offset = match.end()
    if not tokens or offset != len(cigar):
        raise AuditError("bad_cigar", f"invalid CIGAR at character {offset + 1}")
    end_index = len(tokens) - 1
    left_soft = int(tokens[0][1] == "H")
    right_soft = end_index - int(tokens[-1][1] == "H")
    query = 0
    pos = start0
    blocks = []
    for index, (length, op) in enumerate(tokens):
        if op == "H" and index not in (0, end_index):
            raise AuditError("hard_clip_position", "hard clipping must be outermost")
        if op == "S" and index not in (left_soft, right_soft):
            raise AuditError("soft_clip_position", "soft clipping must be terminal, inside hard clips")
        if op in "MIS=X":
            query += length
        if op in "M=X" and length:
            if blocks and blocks[-1][1] == pos:
                blocks[-1] = (blocks[-1][0], pos + length)
            else:
                blocks.append((pos, pos + length))
        if op in "MDN=X":
            pos += length
    return query, pos, blocks


def add_reference(fields, refs):
    tags = {}
    for field in fields[1:]:
        name, sep, value = field.partition(":")
        if not sep or name in tags:
            raise AuditError("bad_sq", "malformed or duplicate @SQ field")
        tags[name] = value
    name = tags.get("SN")
    if not name or name in ("*", "=") or name in refs:
        raise AuditError("bad_sq", "@SQ needs a unique SN")
    size = unsigned(tags.get("LN", ""), MAX_POS, "ln")
    if size < 1 or tags.get("TP", "linear") not in ("linear", "circular"):
        raise AuditError("bad_sq", "@SQ needs positive LN and a recognized topology")
    refs[name] = (size, tags.get("TP", "linear"))


def add_interval(events, start, end, depth=1):
    if end > start and depth:
        for point, delta in ((start, depth), (end, -depth)):
            events[point] += delta
            if not events[point]:
                del events[point]


def add_blocks(events, blocks, ring_length):
    for start, end in blocks:
        if ring_length is None:
            add_interval(events, start, end)
            continue
        # Whole laps contribute uniform depth, even when a block starts mid-ring.
        laps, rest = divmod(end - start, ring_length)
        add_interval(events, 0, ring_length, laps)
        left = start % ring_length
        right = left + rest
        add_interval(events, left, min(right, ring_length))
        add_interval(events, 0, max(0, right - ring_length))


def segments(events):
    depth = 0
    previous = 0
    for pos, change in sorted(events.items()):
        if not change:
            continue
        if depth:
            yield [previous, pos, depth]
        depth += change
        previous = pos


def inspect(fields, refs, has_dictionary, exclude):
    if len(fields) < 11:
        raise AuditError("short_record", "expected at least 11 tab-separated fields")
    name, flag_text, ref, pos_text, mq, cigar, _, _, _, seq, qual = fields[:11]
    flag = unsigned(flag_text, 65535, "flag")
    pos = unsigned(pos_text, MAX_POS, "pos")
    unsigned(mq, 255, "mapq")
    if qual != "*" and (seq == "*" or len(qual) != len(seq)):
        raise AuditError("quality_length", "QUAL requires SEQ of the same length")
    if flag & 4:
        return {"status": "unmapped"}, []
    if has_dictionary and ref != "*" and ref not in refs:
        raise AuditError("unknown_reference", "RNAME is absent from the @SQ dictionary")
    size, topology = refs.get(ref, (None, "linear"))
    if size is not None and pos > size:
        raise AuditError("out_of_bounds", "POS exceeds @SQ LN")
    if cigar == "*":
        return {"status": "unavailable"}, []
    # A missing position still permits a relative CIGAR/SEQ length audit.
    start = pos - 1 if pos else 0
    query, end, blocks = parse_cigar(cigar, start)
    if seq != "*" and query != len(seq):
        raise AuditError("query_length", f"CIGAR consumes {query} query bases, SEQ has {len(seq)}")
    if ref == "*" or not pos:
        return {"status": "unavailable"}, []
    if size is not None and topology == "linear" and end > size:
        raise AuditError("out_of_bounds", "reference coordinates exceed @SQ LN")
    return {
        "status": "filtered" if flag & exclude else "included",
        "ref": ref, "start0": start, "end0_unrolled": end, "query_consumed": query,
        "reference_consumed": end - start, "aligned_bases": sum(b-a for a,b in blocks),
    }, blocks


def audit(lines, exclude=DEFAULT_EXCLUDE, compact=False):
    refs = {}
    events = defaultdict(Counter)
    counts = dict.fromkeys(["included", "filtered", "unmapped", "unavailable", "invalid"], 0)
    records = None if compact else []
    diagnostics = []
    diagnostic_counts = Counter()

    def diagnose(line, error):
        diagnostic_counts[error.code] += 1
        if not compact or len(diagnostics) < 50:
            diagnostics.append({"line": line, "code": error.code, "message": str(error)})

    has_dictionary = False
    started = False
    for line_number, raw in enumerate(lines, 1):
        fields = raw.rstrip("\r\n").split("\t")
        if fields[0].startswith("@"):
            try:
                if started:
                    raise AuditError("late_header", "header follows alignment data")
                if fields[0] == "@SQ":
                    has_dictionary = True
                    add_reference(fields, refs)
            except AuditError as error:
                diagnose(line_number, error)
            continue
        started = True
        try:
            row, blocks = inspect(fields, refs, has_dictionary, exclude)
            if row["status"] == "included":
                ref = row["ref"]
                size, topology = refs.get(ref, (None, "linear"))
                add_blocks(events[ref], blocks, size if topology == "circular" else None)
        except AuditError as error:
            diagnose(line_number, error)
            row = {"status": "invalid"}
        if records is not None:
            records.append({"line": line_number, "name": fields[0], **row})
        counts[row["status"]] += 1
    names = list(refs) + sorted(events.keys() - refs.keys())
    coverage = {ref: list(segments(events[ref])) for ref in names}
    summary = {}
    for ref, runs in coverage.items():
        summary[ref] = {
            "covered_bases": sum(end-start for start, end, depth in runs),
            "aligned_bases": sum((end-start)*depth for start, end, depth in runs),
            "max_depth": max((depth for _, _, depth in runs), default=0),
        }
    return {
        "format": "samledger-1", "exclude_flags": exclude,
        "coordinates": "0-based, half-open", "counts": counts,
        "records": records, "diagnostics": diagnostics, "diagnostic_counts": dict(diagnostic_counts),
        "diagnostic_limit": 50 if compact else None, "coverage": coverage, "reference_summary": summary,
    }


def flag_mask(text):
    try:
        value = int(text, 0)
        if 0 <= value <= 65535:
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("use decimal or 0x-prefixed FLAGS in range 0..65535")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sam", help="SAM text path or - for standard input")
    parser.add_argument("--exclude-flags", type=flag_mask, default=DEFAULT_EXCLUDE,
                        help="additional to unmapped; default 0x700 (secondary, QC fail, duplicate)")
    parser.add_argument("--compact", action="store_true",
                        help="omit per-record details; keep exact aggregates, plus first 50 diagnostic examples")
    args = parser.parse_args(argv)
    try:
        with (nullcontext(sys.stdin) if args.sam == "-" else open(args.sam, encoding="utf-8")) as handle:
            report = audit(handle, args.exclude_flags, args.compact)
        json.dump(report, sys.stdout, indent=2)
        print()
    except (OSError, UnicodeError) as error:
        print(f"samledger: {error}", file=sys.stderr)
        return 2
    return int(bool(report["diagnostic_counts"]))


if __name__ == "__main__":
    sys.exit(main())
