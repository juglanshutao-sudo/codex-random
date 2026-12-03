"""Collect voice intervals, then find conflicts on effective destination keys."""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass

from smf import Meter


@dataclass(slots=True)
class Hit:
    track: int
    source: int
    first: object
    last: object = None

    def ref(self):
        return {"track": self.track, "source": self.source, "on_tick": self.first.tick,
                "on_event": self.first.index, "off_tick": None if self.last is None else self.last.tick,
                "off_event": None if self.last is None else self.last.index}


def ends_before(hit, track, event):
    end = hit.last
    if end is None:
        return False
    return end.tick < event.tick or (
        end.tick == event.tick and hit.track == track and end.index < event.index)


def pressures_on_hits(points, hits):
    """Sweep in ticks, keeping both possible orders for simultaneous tracks."""
    ordered = sorted(hits, key=lambda h: h.first.tick)
    i = 0
    active = []
    for track, event in sorted(points, key=lambda point: point[1].tick):
        while i < len(ordered) and ordered[i].first.tick <= event.tick:
            active.append(ordered[i])
            i += 1
        active = [h for h in active if h.last is None or h.last.tick >= event.tick]
        for hit in active:
            if hit.track == track and hit.first.tick == event.tick and hit.first.index > event.index:
                continue
            if not ends_before(hit, track, event):
                yield track, event, hit


def run(ppqn, tracks, selected, channel, mapping):
    meter = Meter(ppqn, tracks[0])
    issues, patches = [], []
    counters, first_ticks = defaultdict(Counter), {}
    groups, orphans = defaultdict(list), []
    destinations = set()
    source_hits, incoming, outgoing = defaultdict(list), defaultdict(list), defaultdict(list)
    for track_no, events in enumerate(tracks, 1):
        pending = defaultdict(deque)
        for ev in events:
            if not ev.keyed or (ev.status & 15) + 1 != channel:
                continue
            key = ev.data[0]
            target = mapping.get(key, key) if track_no == selected else key
            if track_no == selected:
                destinations.add((ev.port, target))
                counter = counters[key]
                first_ticks.setdefault(key, ev.tick)
                if not ev.note:
                    counter["poly_pressure"] += 1
                else:
                    counter["on" if ev.on else "off" if ev.status >> 4 == 8 else "zero_velocity_on"] += 1
                if key in mapping:
                    patches.append((ev.offset, target))
            if not ev.note:
                incoming[ev.port, key].append((track_no, ev))
                outgoing[ev.port, target].append((track_no, ev))
                continue
            queue = pending[ev.port, key]
            if ev.on:
                hit = Hit(track_no, key, ev)
                queue.append(hit)
                groups[ev.port, target].append(hit)
                source_hits[ev.port, key].append(hit)
            elif queue:
                hit = queue.popleft()
                hit.last = ev
                if track_no == selected:
                    counters[key]["pairs"] += 1
            else:
                orphans.append((ev.port, target, track_no, ev))

    def issue(kind, tick, **fields):
        issues.append({"kind": kind, "tick": tick, "position": meter.at(tick), **fields})

    if not counters:
        issue("empty-selection", 0, track=selected, channel=channel)
    for key, first in first_ticks.items():
        if key not in mapping:
            issue("unmapped", first, source=key, events=sum(
                counters[key][name] for name in ("on", "off", "zero_velocity_on", "poly_pressure")))
    for port_key in sorted(destinations):
        port, target = port_key
        hits = sorted(groups[port_key], key=lambda h: (h.first.tick, h.track, h.first.index))
        active = []
        for hit in hits:
            # Ends at this tick can still collide with events on a different track.
            active = [old for old in active if old.last is None or old.last.tick >= hit.first.tick]
            if hit.track == selected and hit.last is None:
                issue("unclosed-on", hit.first.tick, port=port, target=target, hit=hit.ref())
            for old in active:
                if selected not in (old.track, hit.track) or ends_before(old, hit.track, hit.first):
                    continue
                issue("overlap", hit.first.tick, port=port, target=target,
                      hits=[old.ref(), hit.ref()])
            active.append(hit)
    for port, target, track, ev in orphans:
        if track == selected:
            issue("orphan-off", ev.tick, track=track, event=ev.index, port=port, target=target)
        elif (port, target) in destinations:
            for hit in groups[port, target]:
                if hit.track == selected and hit.first.tick <= ev.tick and not ends_before(hit, track, ev):
                    issue("external-orphan-off", ev.tick, track=track, event=ev.index,
                          port=port, target=target, hit=hit.ref())
    for (port, target), points in outgoing.items():
        for track, ev, hit in pressures_on_hits(points, groups[port, target]):
            if hit.source != ev.data[0] and selected in (track, hit.track):
                issue("pressure-cross-key", ev.tick, track=track, event=ev.index, port=port,
                      source=ev.data[0], target=target, hit=hit.ref())
    for (port, key), points in incoming.items():
        if mapping.get(key, key) == key:
            continue
        for track, ev, hit in pressures_on_hits(points, source_hits[port, key]):
            if (track == selected) != (hit.track == selected):
                kind = "pressure-left-behind" if track == selected else "external-pressure-left-behind"
                issue(kind, ev.tick, track=track, event=ev.index, port=port, source=key, hit=hit.ref())
    rows = [{"source": key, "target": mapping.get(key), "on": c["on"], "off": c["off"],
             "zero_velocity_on": c["zero_velocity_on"], "poly_pressure": c["poly_pressure"], "pairs": c["pairs"],
             "first_tick": first_ticks[key]} for key, c in sorted(counters.items())]
    issues.sort(key=lambda x: x["tick"])
    return {"track": selected, "channel": channel, "ppqn": ppqn, "keys": rows,
            "status": "blocked" if issues else "ready", "issues": issues}, patches
