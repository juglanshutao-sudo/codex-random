"""Reconstruct happened-before from a closed set of process logs."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import asdict, dataclass
import argparse
import heapq
import json
import sys


class TraceError(ValueError):
    def __init__(self, code, message, **details):
        super().__init__(message)
        self.report = {"error": code, "message": message, **details}


@dataclass(frozen=True)
class Event:
    id: str
    process: str
    seq: int
    kind: str
    message: str | None = None


@dataclass(frozen=True)
class Edge:
    start: str
    end: str
    kind: str
    label: str


def relation(left, right):
    lower = higher = False
    for a, b in zip(left, right, strict=True):
        lower |= a < b
        higher |= a > b
    if lower and higher:
        return "concurrent"
    if lower:
        return "before"
    if higher:
        return "after"
    return "same"


class Trace:
    def __init__(self, events):
        self.events = {}
        lanes = defaultdict(list)
        messages = defaultdict(dict)
        for e in events:
            if e.id in self.events:
                raise TraceError("duplicate_event", "Event ID occurs twice", event=e.id)
            self.events[e.id] = e
            lanes[e.process].append(e)
            if e.kind in ("send", "receive"):
                endpoints = messages[e.message]
                if e.kind in endpoints:
                    raise TraceError("duplicate_endpoint", "Message endpoint occurs twice",
                                     message_id=e.message, kind=e.kind,
                                     events=[endpoints[e.kind], e.id])
                endpoints[e.kind] = e.id
        if not self.events:
            raise TraceError("empty", "No events supplied")
        self.processes = sorted(lanes)
        self.out = {i: [] for i in self.events}
        indegree = dict.fromkeys(self.events, 0)

        def link(start, end, kind, label):
            self.out[start].append(Edge(start, end, kind, label))
            indegree[end] += 1

        for process, lane in sorted(lanes.items()):
            lane.sort(key=lambda e: e.seq)
            for index, e in enumerate(lane):
                if e.seq != index + 1:
                    raise TraceError("bad_sequence", "Local sequence must be exactly 1..n",
                                     process=process, expected=index + 1, actual=e.seq, event=e.id)
                if index:
                    link(lane[index - 1].id, e.id, "local", process)
        for message, endpoints in sorted(messages.items()):
            if len(endpoints) != 2:
                raise TraceError("unmatched", "Message requires one send and one receive",
                                 message_id=message, observed=endpoints)
            link(endpoints["send"], endpoints["receive"], "message", message)
        self._propagate(indegree)

    def _propagate(self, indegree):
        columns = {p: i for i, p in enumerate(self.processes)}
        self.clocks = {i: [0] * len(columns) for i in self.events}
        ready = [i for i in self.events if not indegree[i]]
        heapq.heapify(ready)
        self.order = []
        while ready:
            current = heapq.heappop(ready)
            self.order.append(current)
            clock = self.clocks[current]
            clock[columns[self.events[current].process]] += 1
            for edge in self.out[current]:
                other = self.clocks[edge.end]
                for i, count in enumerate(clock):
                    other[i] = max(other[i], count)
                indegree[edge.end] -= 1
                if indegree[edge.end] == 0:
                    heapq.heappush(ready, edge.end)
        if len(self.order) != len(self.events):
            pending = {i for i, n in indegree.items() if n}
            previous = {}
            for i in sorted(pending):
                for edge in self.out[i]:
                    if edge.end in pending:
                        previous.setdefault(edge.end, edge)
            # Each residual node has a residual predecessor. Walk back into a cycle.
            node = min(pending)
            visited, backwards = {}, []
            while node not in visited:
                visited[node] = len(backwards)
                edge = previous[node]
                backwards.append(edge)
                node = edge.start
            ring = reversed(backwards[visited[node]:])
            raise TraceError("cycle", "Constraints contain a directed cycle",
                             cycle=[asdict(edge) for edge in ring])

    def require(self, event):
        if event not in self.events:
            raise TraceError("unknown_event", "No such event in this trace", event=event)

    def path(self, start, end):
        queue, previous = deque([start]), {start: None}
        while end not in previous:
            node = queue.popleft()
            for edge in self.out[node]:
                if edge.end not in previous:
                    previous[edge.end] = edge
                    queue.append(edge.end)
        backwards = []
        while end != start:
            edge = previous[end]
            backwards.append(asdict(edge))
            end = edge.start
        return list(reversed(backwards))

    def compare(self, left, right):
        self.require(left)
        self.require(right)
        a, b = self.clocks[left], self.clocks[right]
        result = {"left": left, "right": right, "relation": relation(a, b),
                  "columns": self.processes, "left_clock": a, "right_clock": b}
        if result["relation"] == "concurrent":
            witness = []
            for predicate in (lambda x, y: x > y, lambda x, y: x < y):
                i = next(i for i in range(len(a)) if predicate(a[i], b[i]))
                witness.append({"process": self.processes[i], "left": a[i], "right": b[i]})
            result["opposing_components"] = witness
        elif result["relation"] != "same":
            result["chain"] = (self.path(left, right) if result["relation"] == "before"
                               else self.path(right, left))
        return result

    def report(self):
        return {"columns": self.processes,
                "events": [{**asdict(self.events[i]), "clock": self.clocks[i]} for i in self.order],
                "edges": [asdict(edge) for i in self.order for edge in self.out[i]]}

    def concurrent(self, event):
        self.require(event)
        clock = self.clocks[event]
        return {"event": event, "concurrent_with": [i for i in self.order
                if relation(clock, self.clocks[i]) == "concurrent"]}

    def cut(self, frontiers):
        """Inspect one per-process prefix, including exactly the messages in flight."""
        limits = dict.fromkeys(self.processes, 0)
        for event_id in frontiers:
            self.require(event_id)
            edge = self.events[event_id]
            if limits[edge.process]:
                raise TraceError("duplicate_frontier", "Give one frontier per process", process=edge.process)
            limits[edge.process] = edge.seq
        included = {e.id for e in self.events.values() if e.seq <= limits[e.process]}
        in_flight, violations = [], []
        for source in self.order:
            for edge in self.out[source]:
                if edge.kind != "message":
                    continue
                if edge.start in included and edge.end not in included:
                    in_flight.append(asdict(edge))
                if edge.start not in included and edge.end in included:
                    violations.append(asdict(edge))
        return {"frontiers": limits, "events_in_cut": len(included),
                "consistent": not violations, "receives_without_send": violations,
                "sent_not_received": in_flight}

    def audit(self):
        # Traverse directly from process sequence numbers and message endpoint IDs.
        # The independent search does not consume graph edges or topological order.
        by_position = {(e.process, e.seq): e.id for e in self.events.values()}
        receivers = {e.message: e.id for e in self.events.values() if e.kind == "receive"}
        senders = {e.message: e.id for e in self.events.values() if e.kind == "send"}

        def reachable(source, step, kind, partners):
            reached = set()
            stack = [source]
            while stack:
                e = self.events[stack.pop()]
                neighbors = [by_position.get((e.process, e.seq + step))]
                if e.kind == kind:
                    neighbors.append(partners[e.message])
                for target in neighbors:
                    if target is not None and target not in reached:
                        reached.add(target)
                        stack.append(target)
            return reached

        counts = defaultdict(int)
        for source in self.events:
            successors = reachable(source, 1, "send", receivers)
            predecessors = reachable(source, -1, "receive", senders)
            for target in self.events:
                expected = ("same" if source == target else "before" if target in successors
                            else "after" if target in predecessors else "concurrent")
                result = relation(self.clocks[source], self.clocks[target])
                if result != expected:
                    raise TraceError("audit_failed", "Reachability disagrees with clocks",
                                     source=source, target=target, clock_relation=result,
                                     reachability_relation=expected)
                counts[result] += 1
        return {"events": len(self.events), "ordered_pairs": len(self.events) ** 2,
                "relations": dict(sorted(counts.items())), "reachability_checked": True}


def parse_event(row):
    if not isinstance(row, dict):
        raise ValueError("each line must be an object")
    kind = row.get("kind")
    if kind not in ("send", "receive", "local"):
        raise ValueError("kind must be local, send or receive")
    required = {"id", "process", "seq", "kind"}
    if kind != "local":
        required.add("message")
    if set(row) != required:
        raise ValueError(f"expected fields {sorted(required)}")
    for key in required - {"seq", "kind"}:
        value = row[key]
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise ValueError(f"{key} must be a nonblank printable string")
    if type(row["seq"]) is not int or row["seq"] < 1:
        raise ValueError("seq must be a positive integer")
    return Event(**row)


def unique_fields(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError(f"duplicate field {key}")
        row[key] = value
    return row


def read_events(paths):
    for path in paths:
        with open(path, "rb") as stream:
            for n, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line.decode("utf-8"), object_pairs_hook=unique_fields)
                    yield parse_event(data)
                except (ValueError, RecursionError) as error:
                    raise TraceError("invalid_record", str(error), file=path, line=n) from error


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [("clocks", "export all events, vectors and direct edges"),
                            ("compare", "explain a pair of events"),
                            ("concurrent", "list events incomparable with one event"),
                            ("cut", "inspect a consistent-cut candidate and channel state"),
                            ("audit", "cross-check every ordered pair by reachability")]:
        sub = subs.add_parser(name, help=help_text)
        if name == "cut":
            sub.add_argument("--through", action="append", default=[], metavar="EVENT",
                             help="include this process through EVENT (repeat for other processes)")
        if name == "compare":
            sub.add_argument("left")
            sub.add_argument("right")
        if name == "concurrent":
            sub.add_argument("event")
        sub.add_argument("logs", nargs="+", help="UTF-8 JSON Lines trace file(s)")
    args = parser.parse_args(argv)
    try:
        trace = Trace(read_events(args.logs))
        if args.command == "compare":
            result = trace.compare(args.left, args.right)
        elif args.command == "concurrent":
            result = trace.concurrent(args.event)
        elif args.command == "cut":
            result = trace.cut(args.through)
        elif args.command == "audit":
            result = trace.audit()
        else:
            result = trace.report()
    except TraceError as error:
        print(json.dumps(error.report, ensure_ascii=False), file=sys.stderr)
        return 1
    except OSError as error:
        print(json.dumps({"error": "io", "message": str(error)}), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
