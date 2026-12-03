"""Replay a workload on two tables and a dictionary. Python 3.10+."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from metrics import Sample
from engine import FormatError, Table, Trace, capacity_ok, oracle_apply


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FormatError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=strict_object)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise FormatError(f"{path}: {exc}") from exc


def fields(obj, required, optional=()):
    return isinstance(obj, dict) and set(required) <= set(obj) <= set(required) | set(optional)


def validate_op(op, context):
    if not isinstance(op, dict) or op.get("op") not in ("put", "get", "del"):
        raise FormatError(f"{context}: expected put, get or del")
    names = ("op", "key", "value") if op["op"] == "put" else ("op", "key")
    if (not fields(op, names) or type(op["key"]) is not int
            or ("value" in op and type(op["value"]) is not str)):
        raise FormatError(f"{context}: integer key required; only put takes a text value")


def workload(path):
    data = read_json(path)
    if not fields(data, ("capacity", "ops"), ("title",)):
        raise FormatError("workload needs capacity and ops; optional text title")
    capacity_ok(data["capacity"])
    if "title" in data and not isinstance(data["title"], str):
        raise FormatError("title must be text")
    if not isinstance(data["ops"], list):
        raise FormatError("ops must be an array")
    for number, op in enumerate(data["ops"], 1):
        validate_op(op, f"operation {number}")
    identity = {"capacity": data["capacity"], "ops": data["ops"]}
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return data, digest


def contents(table):
    return dict(row for row in table.slots if row is not None)


class Match:
    def __init__(self, capacity):
        self.capacity = capacity
        self.tables = [Table(capacity, name) for name in ("robin", "linear")]
        self.model = {}
        self.cursor = 0

    def play(self, op, detail=False):
        result = oracle_apply(self.model, self.capacity, op)
        traces = []
        for table in self.tables:
            trace = Trace(detail)
            actual = table.apply(op, trace)
            if actual != result or table.size != len(self.model):
                raise RuntimeError(f"oracle mismatch at operation {self.cursor + 1} in {table.policy}")
            traces.append(trace)
        self.cursor += 1
        return result, traces

    def check_contents(self):
        for t in self.tables:
            if contents(t) != self.model:
                raise RuntimeError(f"contents disagree in {t.policy} at operation {self.cursor}")

    def snapshot(self, digest):
        self.check_contents()
        return {"format": "probe-ledger/1", "capacity": self.capacity, "workload_sha256": digest,
                "completed": self.cursor, **{t.policy: t.image() for t in self.tables}}

    @classmethod
    def reopen(cls, doc):
        if (not fields(doc, ("format", "capacity", "workload_sha256", "completed", "robin", "linear"))
                or doc["format"] != "probe-ledger/1"):
            raise FormatError("unknown snapshot schema")
        capacity = capacity_ok(doc["capacity"])
        if type(doc["completed"]) is not int or doc["completed"] < 0:
            raise FormatError("snapshot completed must be a nonnegative integer")
        if not isinstance(doc["workload_sha256"], str) or not re.fullmatch("[0-9a-f]{64}", doc["workload_sha256"]):
            raise FormatError("invalid snapshot workload digest")
        result = cls(capacity)
        result.tables = [Table.restore(capacity, name, doc[name]) for name in ("robin", "linear")]
        result.model = contents(result.tables[0])
        if result.model != contents(result.tables[1]):
            raise FormatError("snapshot policies disagree on key/value contents")
        if doc["completed"] < len(result.model):
            raise FormatError("snapshot cursor is smaller than its live count")
        result.cursor = doc["completed"]
        return result


def write_snapshot(path, doc):
    target = Path(path)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                         prefix=f".{target.name}.", delete=False) as f:
            temp = Path(f.name)
            json.dump(doc, f, indent=2)
            f.write("\n")
        os.replace(temp, target)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def ring(table):
    items = ["·" if row is None else f"{row[0]}^{table.distance(row[0], i)}"
             for i, row in enumerate(table.slots)]
    return " ".join(f"[{i}] {v}" for i, v in enumerate(items))


def show_detail(match, before, traces):
    for table, initial, trace in zip(match.tables, before, traces):
        print(f"  {table.policy}  before  {initial}")
        for event in trace.events:
            action = event["action"]
            details = " ".join(f"{k}={v if v is not None else '·'}"
                               for k, v in event.items() if k != "action")
            print(f"    {action:<12} {details}".rstrip())
        print(f"  {table.policy}  after   {ring(table)}")


def verify_prefix(match, doc, data, digest):
    if (doc["workload_sha256"] != digest or match.capacity != data["capacity"]
            or match.cursor > len(data["ops"])):
        raise FormatError("checkpoint does not match this workload")
    expected = Match(data["capacity"])
    for op in data["ops"][:match.cursor]:
        expected.play(op)
    for saved, rebuilt in zip(match.tables, expected.tables):
        for pos, (actual, wanted) in enumerate(zip(saved.slots, rebuilt.slots)):
            if actual != wanted:
                raise FormatError(
                    f"{saved.policy} slot {pos} differs from replayed prefix {match.cursor}: "
                    f"saved {actual!r}, expected {wanted!r}"
                )


def run(args):
    source = Path(args.workload)
    data, digest = workload(source)
    if args.save and Path(args.save).resolve() == source.resolve():
        raise FormatError("snapshot destination must differ from workload")
    match = Match(data["capacity"])
    ops = data["ops"]
    if args.resume:
        doc = read_json(args.resume)
        match = Match.reopen(doc)
        verify_prefix(match, doc, data, digest)
    start = match.cursor
    end = args.step if args.step is not None else (len(ops) if args.through is None else args.through)
    if args.step is not None and not start < end <= len(ops):
        raise FormatError(f"step must be in [{start + 1}, {len(ops)}] after checkpoint")
    if not start <= end <= len(ops):
        raise FormatError(f"through must be in [{start}, {len(ops)}]")
    print(f"{json.dumps(data.get('title', 'Probe ledger'), ensure_ascii=True)}  |  capacity {match.capacity}  |  operations {start} → {end}")
    counts = defaultdict(Sample)
    for i in range(start, end):
        op = ops[i]
        detail = args.step == i + 1 or (args.trace and args.step is None)
        before = [ring(t) for t in match.tables] if detail else None
        result, traces = match.play(op, detail)
        if args.stats:
            for t, tr in zip(match.tables, traces):
                counts[t.policy, op['op'], result[0]].add(tr)
        if args.step is None or detail:
            value = "" if result[1] is None else " " + json.dumps(result[1], ensure_ascii=True)
            counters = "   ".join(f"{t.policy} {tr.reads}r/{tr.writes}w" for t, tr in zip(match.tables, traces))
            print(f"#{i + 1:03d} {op['op']:3} {op['key']:>4}  {result[0]}{value}   {counters}")
        if detail:
            show_detail(match, before, traces)
    match.check_contents()
    print(f"verified {match.cursor}/{len(ops)} operations | {len(match.model)} live | slot legend key^DIB")
    for t in match.tables:
        print(f"{t.policy:<6}  {ring(t)}")
    if args.stats:
        print(f'interval ({start}, {end}] | policy op result n mean_reads p50 p95 max mean_writes')
        for group, sample in sorted(counts.items()):
            print(' '.join(group), '%d %.2f %d %d %d %.2f' % sample.summary())
    if args.save:
        write_snapshot(args.save, match.snapshot(digest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    play = subs.add_parser("replay", help="run both policies and check against a dictionary")
    play.add_argument("workload")
    mode = play.add_mutually_exclusive_group()
    mode.add_argument("--through", type=int, help="stop after this many operations (inclusive)")
    mode.add_argument("--step", type=int, help="print the events of one numbered operation then stop")
    play.add_argument("--trace", action="store_true", help="show each visited slot")
    play.add_argument("--stats", action="store_true", help="report probe distributions for this interval")
    play.add_argument("--save", metavar="FILE", help="atomically save both layouts")
    play.add_argument("--resume", metavar="FILE", help="validate checkpoint against this workload then continue")
    inspect = subs.add_parser("inspect", help="validate and print a saved snapshot")
    inspect.add_argument("snapshot")
    inspect.add_argument("--workload", help="verify physical layouts against the original workload prefix")
    args = parser.parse_args()
    try:
        if args.cmd == "inspect":
            doc = read_json(args.snapshot)
            match = Match.reopen(doc)
            if args.workload:
                data, digest = workload(args.workload)
                verify_prefix(match, doc, data, digest)
                print(f"workload prefix verified: operations 1..{match.cursor}" if match.cursor
                      else "workload prefix verified: empty prefix")
            else:
                print("layout structure verified; workload prefix unchecked")
            print(f"checkpoint after {match.cursor} | {len(match.model)}/{match.capacity} live | key^DIB")
            for table in match.tables:
                print(f"{table.policy:<6}  {ring(table)}")
        else:
            run(args)
    except (FormatError, OSError) as exc:
        parser.exit(2, f"ledger: {exc}\n")


if __name__ == "__main__":
    main()
