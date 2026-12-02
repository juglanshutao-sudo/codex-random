#!/usr/bin/env python3
"""Read-only MusicXML cursor and rhythmic occupancy inspector."""
import argparse
from bisect import bisect_left, bisect_right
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


class ScaleError(InputError):
    """The divisions map cannot certify this cursor trace."""


class DivisionScale:
    """Index score-order unit changes, including declarations in later XML voices."""

    def __init__(self, measure, inherited, infer=True):
        # Before decoding quarter-note positions, use division counts on each
        # local segment. Legal cursor moves stay in one such segment. A later
        # voice can therefore supply an earlier declaration after a rewind.
        self.starts = [Z]
        self.rates = [inherited]
        self.infer = infer
        self.declared = set()
        self.attribute_positions = {}
        if not infer:
            return

        tick = Z
        declarations = {}
        if any(el.find("divisions") is not None for el in measure.findall("attributes")):
            for child, el in enumerate(measure, 1):
                if el.tag == "attributes" and el.find("divisions") is not None:
                    value = positive(el.findtext("divisions"), "divisions")
                    if tick < 0:
                        raise ScaleError(f"divisions declaration before left barline at child {child}")
                    if tick in declarations and declarations[tick][0] != value:
                        raise ScaleError(f"conflicting divisions at the same position, child {child}")
                    declarations.setdefault(tick, (value, []))[1].append(child)
                elif el.tag in ("note", "forward", "backup"):
                    if el.find("grace") is not None or el.find("chord") is not None:
                        continue
                    count = positive(el.findtext("duration"), f"duration at child {child}")
                    tick += -count if el.tag == "backup" else count

        prior_tick = position = Z
        for tick, (rate, children) in sorted(declarations.items()):
            if tick > prior_tick:
                if self.rates[-1] is None:
                    raise ScaleError(f"missing divisions before declaration at child {children[0]}")
                position += (tick - prior_tick) / self.rates[-1]
            if tick == 0:
                self.rates[0] = rate
            elif rate != self.rates[-1]:
                self.starts.append(position)
                self.rates.append(rate)
            for child in children:
                self.attribute_positions[child] = position
            prior_tick = tick

    def declare(self, child, position, extent, raw):
        if self.infer:
            predicted = self.attribute_positions[child]
            if predicted != position:
                raise ScaleError(f"divisions at child {child} reached at {position}q but mapped to "
                                 f"{predicted}q; cannot reconcile the declaration")
            return
        rate = positive(raw, "divisions")
        if rate != self.rate(position):
            if position < extent or position in self.declared:
                raise ScaleError(f"retroactive or conflicting divisions at child {child}")
            if position == 0:
                self.rates[0] = rate
            else:
                self.starts.append(position)
                self.rates.append(rate)
        self.declared.add(position)

    def rate(self, position, backward=False):
        # A backup starting exactly on a change uses the scale to its left.
        search = bisect_left if backward else bisect_right
        return self.rates[max(0, search(self.starts, position) - 1)]

    def check_move(self, tag, child, start, end):
        low, high = sorted((start, end))
        index = max(1, bisect_right(self.starts, low))
        if index < len(self.starts) and self.starts[index] < high:
            raise ScaleError(f"{tag} at child {child} from {start}q crosses divisions "
                             f"change at {self.starts[index]}q; split the move at the change")


def audit_bar(m, state, part, ordinal, last):
    original = state.copy()
    try:
        scale = DivisionScale(m, state["divisions"])
        return replay_bar(m, state, part, ordinal, last, scale)
    except ScaleError as inferred_error:
        # A sustained note can span scales, so its raw duration need not be a
        # distance on the tick grid. Recover when declarations can be placed
        # directly in chronological order, validating every move again.
        state.update(original)
        try:
            return replay_bar(m, state, part, ordinal, last, DivisionScale(m, state["divisions"], infer=False))
        except InputError:
            raise inferred_error from None


def replay_bar(m, state, part, ordinal, last, scale):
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
                scale.declare(index, pos, extent, el.findtext("divisions"))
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
        # A chord member may be encoded after the cursor has reached a new scale.
        onset = anchor["start"] if chord and anchor is not None else pos
        rate = scale.rate(onset, backward=tag == "backup")
        if not grace and rate is None:
            raise InputError(f"missing divisions at child {index}")
        raw = None if grace else positive(el.findtext("duration"), f"duration at child {index}")
        length = Z if grace else raw / rate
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
        if tag in ("backup", "forward"):
            scale.check_move(tag, index, before, pos)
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
                           cursor_before=str(before), cursor_after=str(pos),
                           duration_units=None if raw is None else str(raw),
                           divisions=None if rate is None else str(rate)))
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
    state["divisions"] = scale.rates[-1]
    changes = [dict(q=str(q), divisions=str(d)) for q, d in zip(scale.starts, scale.rates) if d is not None]
    return dict(division_map=changes, part=part, measure=m.get("number", "?"), ordinal=ordinal, meter=meter,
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
            if args.timeline:
                print("  divisions/q  " + ", ".join(f"{c['q']}q={c['divisions']}" for c in r["division_map"]))
            for e in r.get("events", []):
                print(f"  #{e['child']:2} {e['kind']:11} v{e['voice'] or '—'} st{e['staff'] or '—'}  {e['start']}..{e['end']}q  cursor {e['cursor_before']}→{e['cursor_after']}  units {e['duration_units'] or '—'} / {e['divisions'] or '—'}")
        print(f"{counts['error']} errors, {counts['review']} for review, {counts['info']} informational")
    return int(args.fail_on != "never" and (counts["error"] > 0 or (args.fail_on == "review" and counts["review"] > 0)))


if __name__ == "__main__":
    sys.exit(main())
