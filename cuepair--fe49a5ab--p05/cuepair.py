#!/usr/bin/env python3
"""Pair two independently segmented SRT tracks on the same timeline."""
import argparse
from collections import defaultdict
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile


@dataclass(frozen=True)
class Cue:
    position: int
    identifier: str
    start_ms: int
    end_ms: int
    text: str


STAMP = r"([0-9]{2,}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})"
TIMING = re.compile(STAMP + r"[ \t]+-->[ \t]+" + STAMP)


def millis(fields):
    hours, minutes, seconds, ms = map(int, fields)
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + ms


def parse(data):
    text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.strip("\n").split("\n")
    cues = []
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        header = i
        identifier = lines[i].strip()
        match = TIMING.fullmatch(lines[i+1].strip()) if i+1 < len(lines) else None
        if not re.fullmatch(r"[0-9]+", identifier) or not match:
            raise ValueError(f"line {header+1}: expected numeric ID then HH:MM:SS,mmm --> HH:MM:SS,mmm")
        start, end = millis(match.groups()[:4]), millis(match.groups()[4:])
        if start >= end or (cues and start < cues[-1].start_ms):
            raise ValueError(f"line {i+2}: cue must have positive duration and chronological start")
        i += 2
        body_start = i
        # Some published tracks start a cue with a whitespace-only layout
        # line. Preserve it when actual caption text follows. A new numbered
        # header after the blank still denotes a genuinely empty cue.
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i != body_start and (i == len(lines) or
                                (i+1 < len(lines) and TIMING.fullmatch(lines[i+1].strip()))):
            raise ValueError(f"line {header+1}: empty cue text")
        while i < len(lines) and lines[i].strip():
            if TIMING.fullmatch(lines[i].strip()):
                raise ValueError(f"line {i+1}: unexpected timestamp inside cue text (missing blank line?)")
            i += 1
        if body_start == i:
            raise ValueError(f"line {header+1}: empty cue text")
        cues.append(Cue(len(cues)+1, identifier, start, end, "\n".join(lines[body_start:i])))
    return cues


@dataclass(frozen=True)
class Match:
    i: int
    j: int
    left_count: int
    right_count: int
    iou: int  # thousandths of union time
    gain: int


def overlaps(left, right):
    """Produce just the cross-track pairs with positive duration in common."""
    active = (set(), set())
    events = sorted((t, flag, lane, i)
                    for lane, track in enumerate((left, right))
                    for i, cue in enumerate(track)
                    for t, flag in ((cue.start_ms, 1), (cue.end_ms, 0)))
    for _, opening, lane, i in events:
        if opening:
            for j in active[1-lane]:
                yield (i,j) if lane == 0 else (j,i)
            active[lane].add(i)
        else:
            active[lane].remove(i)


def groups(pivot, track, partners):
    """Enumerate runs of adjacent cues that actually overlap the pivot."""
    for first in sorted(partners):
        total = covered = 0
        end = -1
        for i in range(first, first+3):
            if i not in partners:
                break
            cue = track[i]
            start = max(end, cue.start_ms)
            if start < cue.end_ms:
                total += cue.end_ms - start
                covered += max(0, min(pivot.end_ms, cue.end_ms) - max(pivot.start_ms, start))
            end = max(end, cue.end_ms)
            union = pivot.end_ms - pivot.start_ms + total - covered
            yield first, i-first+1, 1000*covered//union


def candidates(left, right):
    partners = (defaultdict(set), defaultdict(set))
    for i,j in overlaps(left, right):
        partners[0][i].add(j)
        partners[1][j].add(i)
    for side, (pivots, track) in enumerate(((left,right),(right,left))):
        for p, indices in partners[side].items():
            for q, count, iou in groups(pivots[p], track, indices):
                if side and count == 1:
                    continue
                gain = 2*iou - 420 - 70*(count-1)
                if gain > 0:
                    if side:
                        yield Match(q,p,count,1,iou,gain)
                    else:
                        yield Match(p,q,1,count,iou,gain)


def select(matches, n, m):
    """Maximum-weight non-crossing chain. Prefix maxima index right endpoints."""
    starts = [[] for _ in range(n+1)]
    ends = [[] for _ in range(n+1)]
    for k, match in enumerate(matches):
        starts[match.i].append(k)
        ends[match.i+match.left_count].append(k)
    tree = [(0,-1)] * (m+2)
    scores = [0] * len(matches)
    previous = [-1] * len(matches)
    best = (0,-1)
    for i in range(n+1):
        for k in ends[i]:
            edge = matches[k]
            p = edge.j + edge.right_count + 1
            while p < len(tree):
                tree[p] = max(tree[p], (scores[k], k))
                p += p & -p
        for k in starts[i]:
            p = matches[k].j+1
            predecessor = (0,-1)
            while p:
                predecessor = max(predecessor, tree[p])
                p -= p & -p
            previous[k] = predecessor[1]
            scores[k] = predecessor[0]+matches[k].gain
            best = max(best,(scores[k],k))
    path = []
    k = best[1]
    while k != -1:
        path.append(matches[k])
        k = previous[k]
    return list(reversed(path))


def align(left, right):
    path = select(list(candidates(left,right)),len(left),len(right))
    rows = []
    i = j = 0
    for edge in [*path, Match(len(left), len(right), 0,0,0,0)]:
        # Unpaired cues retain order within each track and interleave by time.
        while i < edge.i or j < edge.j:
            if j == edge.j or (i < edge.i and left[i].start_ms <= right[j].start_ms):
                rows.append(([i], [], None))
                i += 1
            else:
                rows.append(([], [j], None))
                j += 1
        if edge.left_count:
            rows.append((list(range(i,i+edge.left_count)), list(range(j,j+edge.right_count)), edge.iou))
            i += edge.left_count
            j += edge.right_count
    return rows


def source(path):
    try:
        raw = path.read_bytes()
        cues = parse(raw)
    except (UnicodeError, ValueError) as error:
        raise ValueError(f"{path}: {error}") from error
    return cues, {"name": path.name, "sha256": sha256(raw).hexdigest(), "count": len(cues)}


def parse_pin(value):
    """Inclusive one-based ranges in the original track, independent of SRT IDs."""
    match = re.fullmatch(r"([1-9][0-9]*)(?:-([1-9][0-9]*))?:([1-9][0-9]*)(?:-([1-9][0-9]*))?",value)
    if not match:
        raise ValueError(f"invalid pin {value!r}; use a left:right range such as 2-3:4")
    first, last, start, end = match.groups()
    left, left_end = int(first)-1, int(last or first)
    right, right_end = int(start)-1, int(end or start)
    if left_end <= left or right_end <= right:
        raise ValueError(f"reversed range in pin {value!r}")
    return left, left_end, right, right_end


def manual_iou(left, right):
    # Coverage sweep also handles manually selected many-to-many blocks.
    events = defaultdict(lambda: [0,0])
    for lane, track in enumerate((left,right)):
        for cue in track:
            events[cue.start_ms][lane] += 1
            events[cue.end_ms][lane] -= 1
    active = [0,0]
    previous = common = union = 0
    for time, delta in sorted(events.items()):
        if any(active):
            union += time-previous
        if all(active):
            common += time-previous
        for lane in (0,1):
            active[lane] += delta[lane]
        previous = time
    return 1000*common//union


def anchored(left, right, pins):
    i = j = 0
    # Pins partition the optimisation. Crossing a confirmed block is forbidden.
    parsed = sorted(set(parse_pin(pin) for pin in pins))
    for a, b, c, d in parsed + [(len(left),len(left),len(right),len(right))]:
        if a < i or c < j or b > len(left) or d > len(right):
            raise ValueError("pins must name valid, disjoint ranges in the same order on both tracks")
        for ls, rs, support in align(left[i:a],right[j:c]):
            yield [i+k for k in ls], [j+k for k in rs], support, False
        if a != b:
            yield list(range(a,b)), list(range(c,d)), manual_iou(left[a:b],right[c:d]), True
        i, j = b, d


def span_warnings(left_start, left_end, right_start, right_end):
    span = max(left_end-left_start, right_end-right_start)
    difference = max(abs(left_start-right_start), abs(left_end-right_end))
    if difference > max(4000, span * 0.05):
        return [f"Track boundaries differ by {difference} ms. Verify both tracks use the same cut. "
                "All blocks are included in the review queue."]
    return []


def make_report(left_path, right_path, pins=(), pins_from=None):
    left, lm = source(left_path)
    right, rm = source(right_path)
    pins = list(pins)
    if pins_from:
        old = json.loads(pins_from.read_bytes())
        if old.get("format") != "cuepair/1" or any(old["sources"][side]["sha256"] != src["sha256"]
                                                   for side,src in (("left",lm),("right",rm))):
            raise ValueError("saved pins require the same original tracks in the same order")
        saved = old.get("pins", [])
        if not isinstance(saved, list) or not all(isinstance(p,str) for p in saved):
            raise ValueError("invalid saved pins list")
        pins = saved + pins
    pins = list(dict.fromkeys(pins))
    blocks = []
    warnings = []
    if left and right:
        warnings = span_warnings(left[0].start_ms, max(c.end_ms for c in left),
                                 right[0].start_ms, max(c.end_ms for c in right))
    for a,b,iou,pinned in anchored(left,right,pins):
        status = "unpaired" if iou is None else ("low" if iou < 650 else "time-supported")
        if pinned:
            status = "editor-pinned"
        blocks.append({"block":len(blocks)+1, "status":status, "time_iou": None if iou is None else iou/1000,
                       "left":[asdict(left[i]) for i in a], "right":[asdict(right[i]) for i in b]})
    return {"format":"cuepair/1", "automatic_basis":"timing only", "warnings": warnings, "pins":pins, "sources":{"left":lm, "right":rm}, "blocks":blocks}


def publish(path, report):
    # Both names reside on the same filesystem. link() atomically claims the
    # final name only after all data is written, including competing writers.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".cuepair-", delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with temp.open("w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(temp, path)
        except FileExistsError as error:
            raise ValueError(f"{path} exists. Choose a new output name.") from error
    finally:
        temp.unlink()


def clock(ms):
    seconds, frac = divmod(ms,1000)
    minutes, seconds = divmod(seconds,60)
    hours, minutes = divmod(minutes,60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{frac:03}"


def needs_review(block, report):
    return bool(report.get("warnings")) or block["status"] not in ("time-supported", "supported", "editor-pinned")


def transcript(report, review_only=False):
    if report.get("format") != "cuepair/1":
        raise ValueError("unknown alignment report format")
    if "warnings" not in report:
        # Older reports recorded every timestamp, so their review queue can
        # acquire the same whole-track check without rewriting the file.
        left, right = ([c for block in report["blocks"] for c in block[side]] for side in ("left","right"))
        if left and right:
            report = dict(report, warnings=span_warnings(left[0]["start_ms"], max(c["end_ms"] for c in left),
                                                         right[0]["start_ms"], max(c["end_ms"] for c in right)))
    print(f"LEFT   {report['sources']['left']['name']}")
    print(f"RIGHT  {report['sources']['right']['name']}")
    print("Automatic matches use time overlap only. Verify translation meaning against the source.")
    for warning in report.get("warnings", []):
        print(f"REVIEW  {warning}")
    for block in report["blocks"]:
        if review_only and not needs_review(block, report):
            continue
        iou = block["time_iou"]
        evidence = f"time overlap {iou:.1%}" if iou is not None else "no paired cue"
        status = "time-supported" if block["status"] == "supported" else block["status"]
        print(f"\n[{block['block']:04}]  {status.upper()}  ({evidence})")
        for lane in ("left","right"):
            for cue in block[lane]:
                label = f"{lane[0].upper()}#{cue['position']} {clock(cue['start_ms'])}–{clock(cue['end_ms'])}"
                print(f"  {label}   " + cue['text'].replace("\n", "\n" + " "*(len(label)+5)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    run = sub.add_parser("align",help="align two UTF-8 SRT tracks and save an auditable transcript")
    run.add_argument("left",type=Path)
    run.add_argument("right",type=Path)
    run.add_argument("-o","--output",type=Path,required=True,help="new JSON report")
    run.add_argument("--pin",action="append",default=[],metavar="LEFT:RIGHT",
                     help="confirm contiguous original positions, e.g. 12-13:9 (repeatable)")
    run.add_argument("--pins-from",type=Path,help="reuse confirmed groups from an earlier report on these tracks")
    view = sub.add_parser("show",help="read a saved alignment in the terminal")
    view.add_argument("report",type=Path)
    view.add_argument("--review-only",action="store_true",help="display low-support and unpaired blocks")
    args = parser.parse_args(argv)
    try:
        if args.command == "align":
            report = make_report(args.left, args.right, args.pin, args.pins_from)
            publish(args.output, report)
            blocks = report["blocks"]
            review = sum(needs_review(b, report) for b in blocks)
            print(f"{len(blocks)} blocks, {review} for review. Saved {args.output}")
        else:
            transcript(json.loads(args.report.read_bytes()), args.review_only)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f"cuepair: {error}\n")


if __name__ == "__main__":
    main()
