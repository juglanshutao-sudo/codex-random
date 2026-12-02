#!/usr/bin/env python3
"""Read-only MusicXML cursor and rhythmic occupancy inspector."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

Z = F(0)
LIMIT = 32 * 1024 * 1024


class InputError(ValueError):
    pass


def xml(data):
    if len(data) > LIMIT:
        raise InputError("XML exceeds the 32 MiB per-document limit")
    root = ET.fromstring(data)
    for el in root.iter():
        el.tag = el.tag.rsplit("}", 1)[-1]
    return root


def load_score(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            def member(name):
                if archive.getinfo(name).file_size > LIMIT:
                    raise InputError(f"{name} exceeds the 32 MiB member limit")
                return archive.read(name)
            manifest = xml(member("META-INF/container.xml"))
            entry = manifest.find("./rootfiles/rootfile")
            if entry is None or not entry.get("full-path"):
                raise InputError("missing MusicXML rootfile in container")
            return xml(member(entry.get("full-path")))
    with open(path, "rb") as source:
        return xml(source.read(LIMIT + 1))


def positive(raw, what):
    try:
        n = F(raw or "0")
        if n > 0:
            return n
    except (ValueError, ZeroDivisionError):
        pass
    raise InputError(f"expected positive {what}, found {raw!r}")


def time_spec(element):
    if element.find("senza-misura") is not None:
        return "senza misura", None
    beats = element.findall("beats")
    bases = element.findall("beat-type")
    if not beats or len(beats) != len(bases):
        raise InputError("unpaired beats and beat-type")
    size = Z
    labels = []
    for count, unit in zip(beats, bases):
        label = count.text or ""
        denominator = positive(unit.text, "beat-type")
        size += sum(positive(c.strip(), "beat count") for c in label.split("+")) * 4 / denominator
        labels.append(f"{label}/{unit.text}")
    return " + ".join(labels), size


def gaps(intervals, end):
    cursor = Z
    missing = []
    for start, stop in sorted(intervals):
        if start > cursor and cursor < end:
            missing.append([str(cursor), str(min(start, end))])
        cursor = max(cursor, stop)
    if cursor < end:
        missing.append([str(cursor), str(end)])
    return missing


def audit_bar(m, state, part, ordinal, last):
    pos = extent = Z
    anchor = None
    events, findings = [], []
    lanes = defaultdict(list)
    meter, nominal = state["meter"]
    irregular = False

    def issue(level, code, at, message, index=None, voice=None):
        findings.append(dict(level=level, code=code, q=str(at), message=message, child=index, voice=voice))

    for index, el in enumerate(m, 1):
        tag = el.tag
        if tag == "attributes":
            if el.find("divisions") is not None:
                new_div = positive(el.findtext("divisions"), "divisions")
                if pos and new_div != state["divisions"]:
                    raise InputError("mid-measure divisions change needs score-order reconstruction")
                state["divisions"] = new_div
            for time in el.findall("time"):
                if time.get("number"):
                    raise InputError("staff-specific time signature requires separate meter lanes")
                spec = time_spec(time)
                if pos and spec != state["meter"]:
                    irregular = True
                state["meter"] = spec
                meter, nominal = spec
            continue
        if tag not in ("note", "backup", "forward"):
            continue
        grace = tag == "note" and el.find("grace") is not None
        chord = tag == "note" and el.find("chord") is not None
        if not grace and state["divisions"] is None:
            raise InputError(f"missing divisions at child {index}")
        length = Z if grace else positive(el.findtext("duration"), f"duration at child {index}") / state["divisions"]
        start = pos
        voice = el.findtext("voice") or ("1" if tag == "note" else None)
        staff = el.findtext("staff") or ("1" if tag == "note" else None)
        before = pos
        if tag == "backup":
            pos -= length
            if pos < 0:
                issue("error", "backup-before-zero", pos, "backup moved before the left barline", index)
            stop = pos
            anchor = None
        elif chord:
            if anchor is None or anchor["voice"] != voice or anchor["grace"] != grace:
                issue("error", "orphan-chord", pos, "missing matching preceding chord anchor", index, voice)
            else:
                start = anchor["start"]
                if length > anchor["length"]:
                    issue("error", "long-chord", start, "chord member outlasts its anchoring note", index, voice)
            stop = start + length
        else:
            pos += length
            stop = pos
            if tag == "note":
                anchor = dict(start=start, voice=voice, grace=grace, length=length)
            else:
                anchor = None
        kind = tag
        if grace:
            kind = "grace-chord" if chord else "grace"
        elif chord:
            kind = "chord"
        elif el.find("rest") is not None:
            kind = "rest"
        if voice and tag != "backup" and length > 0 and not chord:
            lanes[voice].append((start, stop, index, kind))
        extent = max(extent, stop, pos)
        events.append(dict(child=index, kind=kind, voice=voice, staff=staff, start=str(start), end=str(stop),
                           cursor_before=str(before), cursor_after=str(pos)))
    if irregular:
        issue("review", "midbar-meter", Z, "meter changed within this bar; inspect encoded extent")
        nominal = None
    elif meter == "unspecified":
        issue("review", "unknown-meter", Z, "no time signature in force")
    if nominal is not None and extent < nominal:
        if m.get("implicit") == "yes":
            issue("info", "implicit-short", extent, f"implicit bar ends before nominal {nominal}q")
        elif ordinal == 1 or last:
            issue("review", "boundary-short", extent, f"short boundary; check pickup or closing bar against {nominal}q")
        else:
            issue("error", "measure-short", extent, f"measure falls short by {nominal - extent}q")
    if nominal is not None and extent > nominal:
        crossing = next((ev for ev in events if F(ev["end"]) > nominal), None)
        issue("error", "measure-over", nominal, f"extends {extent - nominal}q past the barline",
              crossing["child"] if crossing else None, crossing["voice"] if crossing else None)
    voices = {}
    for voice, spans in sorted(lanes.items()):
        high = None
        for a, b, i, kind in sorted(spans):
            if high is not None and a < high:
                issue("error", "voice-overlap", a, "two advancing events occupy the same voice", i, voice)
            high = b if high is None else max(high, b)
        holes = gaps([(a, b) for a, b, _, _ in spans], extent)
        voices[voice] = dict(gaps=holes, occupied=str(extent - sum(F(b) - F(a) for a, b in holes)))
        for a, b in holes:
            issue("info", "voice-gap", a, f"no encoded note, rest or voiced forward through {b}q", voice=voice)
    return dict(part=part, measure=m.get("number", "?"), ordinal=ordinal, meter=meter,
                nominal=None if nominal is None else str(nominal), extent=str(extent), final_cursor=str(pos),
                voices=voices, findings=findings, events=events)


def audit(root, part_id=None):
    if root.tag != "score-partwise":
        raise InputError("expected score-partwise MusicXML")
    parts = root.findall("part")
    if not parts:
        raise InputError("score has no parts")
    rows = []
    for p in parts:
        pid = p.get("id", "?")
        if part_id is not None and pid != part_id:
            continue
        state = dict(divisions=None, meter=("unspecified", None))
        bars = p.findall("measure")
        for n, m in enumerate(bars, 1):
            try:
                rows.append(audit_bar(m, state, pid, n, n == len(bars)))
            except InputError as exc:
                raise InputError(f"{pid} measure {m.get('number', '?')} (ordinal {n}): {exc}") from exc
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="Locate encoded rhythmic occupancy in a partwise MusicXML or MXL file. Offsets use quarter notes from the left barline.")
    ap.add_argument("score", type=Path)
    ap.add_argument("--part", help="select one part ID")
    ap.add_argument("--measure", help="select printed measure number (exact token)")
    ap.add_argument("--timeline", action="store_true", help="include ordered XML events and cursor moves")
    ap.add_argument("--json", action="store_true", help="emit a structured report")
    ap.add_argument("--fail-on", choices=["error", "review", "never"], default="error")
    args = ap.parse_args(argv)
    try:
        rows = audit(load_score(args.score), part_id=args.part)
        if args.measure is not None:
            rows = [r for r in rows if r["measure"] == args.measure]
        if not rows:
            raise InputError("no measures match selection")
    except (InputError, OSError, ET.ParseError, zipfile.BadZipFile, KeyError, RuntimeError) as exc:
        print(f"meterwalk: {exc}", file=sys.stderr)
        return 2
    counts = Counter(f["level"] for r in rows for f in r["findings"])
    if not args.timeline:
        for r in rows:
            del r["events"]
    if args.json:
        print(json.dumps(dict(unit="quarter note", measures=rows, counts=dict(counts)), indent=2))
    else:
        print(f"{args.score.name}  |  {len(rows)} part-measures  |  q = quarter note from left barline")
        for r in rows:
            print(f"{r['part']}  m.{r['measure']} [#{r['ordinal']}]  {r['meter']}  extent {r['extent']}q  nominal {r['nominal'] or '—'}  final cursor {r['final_cursor']}q")
            for f in r["findings"]:
                where = f" v{f['voice']}" if f["voice"] else ""
                if f["child"]:
                    where += f" child {f['child']}"
                print(f"  {f['level']:6} {f['code']}  @{f['q']}q{where}  {f['message']}")
            for e in r.get("events", []):
                print(f"  #{e['child']:2} {e['kind']:11} v{e['voice'] or '—'} st{e['staff'] or '—'}  {e['start']}..{e['end']}q  cursor {e['cursor_before']}→{e['cursor_after']}")
        print(f"{counts['error']} errors, {counts['review']} for review, {counts['info']} informational")
    return int(args.fail_on != "never" and (counts["error"] > 0 or (args.fail_on == "review" and counts["review"] > 0)))


if __name__ == "__main__":
    sys.exit(main())
