"""Event-based CC64 release ledger. All timestamps use exact integer tick*tempo."""
from collections import defaultdict, deque
from hashlib import sha256
from itertools import groupby
from operator import attrgetter

from smf import parse


def cross_track_ties(events):
    """Flag competing events on the same controller, released pitch or tempo."""
    found = []
    for tick, group in groupby(events, key=attrgetter("tick")):
        by_address = defaultdict(list)
        tempos = []
        for e in group:
            if e.kind == "tempo":
                tempos.append(e)
            elif e.kind in ("on", "off") or (e.kind == "cc" and e.data[0] == 64):
                by_address[(e.port, e.channel)].append(e)

        def add(reason, items):
            tracks = {e.track for e in items}
            if len(tracks) > 1:
                found.append(dict(code="cross_track_tie", event=items[0].ref, tick=tick,
                                  reason=reason, events=[e.ref for e in items]))

        if len({e.data[0] for e in tempos}) > 1:
            add("tempo_order", tempos)
        for items in by_address.values():
            if len(items) < 2:
                continue
            pedals = [e for e in items if e.kind == "cc"]
            releases = [e for e in items if e.kind == "off"]
            # Only compare controller and release from different tracks. A
            # simultaneous attack in isolation cannot change a pedal capture.
            if pedals and releases and len({e.track for e in pedals + releases}) > 1:
                add("pedal_and_release", [e for e in items if e.kind in ("cc", "off")])
            if pedals:
                add("pedal_state_order", pedals)
            pedal_up = [e for e in pedals if e.data[1] < 64]
            attacks = [e for e in items if e.kind == "on"]
            if pedal_up and attacks:
                add("pedal_up_and_attack", [e for e in items if e.kind == "on" or (e.kind == "cc" and e.data[1] < 64)])
            by_pitch = defaultdict(list)
            for e in items:
                if e.kind in ("on", "off"):
                    by_pitch[e.data[0]].append(e)
            for peers in by_pitch.values():
                add("same_pitch_order", peers)
    return found


def analyze(blob):
    form, ppqn, count, events = parse(blob)
    ties = cross_track_ties(events)
    result = build_report(events, form, ppqn, count, ties, sha256(blob).hexdigest())
    result["alternate_order"] = "tick, descending track, in-track event"
    if ties:
        alternate_events = sorted(events, key=lambda e: (e.tick, -e.track, e.index))
        alternate = build_report(alternate_events, form, ppqn, count, [], result["sha256"])
        by_onset = {n["onset"]: n for n in alternate["notes"]}
    fields = ("release", "pedal", "end", "end_reason", "pairing", "key_ms", "sounding_ms", "tail_ms", "observed_ms")
    for n in result["notes"]:
        different = ties and any(n[k] != by_onset[n["onset"]][k] for k in fields)
        n["alternate"] = {k: by_onset[n["onset"]][k] for k in fields} if different else None
    return result


def build_report(events, form, ppqn, count, ties, digest):
    rows, warnings, sources, tempos = [], ties.copy(), {}, []
    keys = defaultdict(deque)
    tails = defaultdict(dict)
    pedals = {}
    tempo, clock, last_tick = 500000, 0, 0

    def warn(code, ref, **details):
        warnings.append(dict(code=code, event=ref, **details))

    def describe(e):
        record = dict(tick=e.tick, ms=round(clock / (ppqn * 1000), 6), track=e.track,
                      event=e.index, byte=e.offset, kind=e.kind, data=list(e.data))
        if e.channel:
            record.update(port=e.port, channel=e.channel)
        sources[e.ref] = record

    def finish(row, ref, reason):
        row["end"] = ref
        row["end_reason"] = reason
        row["_finish"] = clock

    for e in events:
        clock += (e.tick - last_tick) * tempo
        last_tick = e.tick
        address = (e.port, e.channel)
        key = (*address, e.data[0]) if e.kind in ("on", "off") else None
        if e.kind == "cc" and e.data[0] not in (64, 66, 120, 121, 123, 124, 125, 126, 127):
            continue
        describe(e)
        if e.kind == "tempo":
            tempo = e.data[0]
            tempos.append(dict(tick=e.tick, us_per_quarter=tempo, event=e.ref))
        elif e.kind == "cc":
            controller, value = e.data
            if controller != 64:
                warn("outside_cc64_model", e.ref, controller=controller)
                continue
            if value >= 64:
                pedals.setdefault(address, e.ref)
            elif address in pedals:
                del pedals[address]
                for pending in tails.pop(address, {}).values():
                    for row in pending:
                        finish(row, e.ref, "pedal_up")
        elif e.kind == "on":
            for row in tails[address].pop(e.data[0], []):
                finish(row, e.ref, "same_pitch_restrike")
            row = dict(id=len(rows) + 1, port=e.port, channel=e.channel, pitch=e.data[0],
                       velocity=e.data[1], onset=e.ref, release=None, pedal=None,
                       end=None, end_reason="open_at_eof", pairing="direct", _start=clock)
            if keys[key]:
                row["pairing"] = "fifo_overlap"
                # Existing held rows have already been marked by prior overlaps,
                # except for the first attack in a new overlap group.
                keys[key][0]["pairing"] = "fifo_overlap"
                warn("overlapping_attacks", e.ref, pitch=e.data[0], port=e.port, channel=e.channel)
            keys[key].append(row)
            rows.append(row)
        elif e.kind == "off":
            if not keys.get(key):
                warn("orphan_note_off", e.ref, pitch=e.data[0], port=e.port, channel=e.channel)
                continue
            row = keys[key].popleft()
            row["release"] = e.ref
            row["_release"] = clock
            if address in pedals:
                row["pedal"] = pedals[address]
                tails[address].setdefault(e.data[0], []).append(row)
            else:
                finish(row, e.ref, "key_up")
    endings = [e.ref for e in events if e.kind == "eot" and e.tick == last_tick]
    for (port, channel), ref in sorted(pedals.items()):
        warn("pedal_still_down", ref, port=port, channel=channel)
    for row in rows:
        start = row.pop("_start")
        release = row.pop("_release", None)
        end = row.pop("_finish", None)
        durations = {"key_ms": None if release is None else release - start,
                     "sounding_ms": None if end is None else end - start,
                     "tail_ms": None if release is None or end is None else end - release,
                     "observed_ms": (clock if end is None else end) - start}
        row.update({k: None if v is None else round(v / (ppqn * 1000), 6)
                    for k, v in durations.items()})
        if end is None:
            warn("open_at_eof", row["onset"], note_id=row["id"],
                 waiting_for="key_up" if release is None else "pedal_up_or_restrike")
    return dict(schema=2, order="tick, ascending track, in-track event", sha256=digest, format=form, ppqn=ppqn,
                tracks=count, eof_tick=last_tick, eof_events=endings,
                default_us_per_quarter=500000, tempos=tempos, notes=rows, warnings=warnings,
                events=sources)
