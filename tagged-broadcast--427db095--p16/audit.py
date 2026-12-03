"""Check a saved --json archive using instruction order and timestamp constraints."""
import argparse
import json
from pathlib import Path

from oracle import sequential


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def compare(actual, expected, path):
    """Check strict JSON types too: the integer 1 and boolean true differ."""
    if type(actual) is not type(expected):
        raise ValueError(f"{path}: expected {type(expected).__name__}")
    if isinstance(expected, dict):
        require(actual.keys() == expected.keys(), f"{path}: incorrect field set")
        for k, v in expected.items():
            compare(actual[k], v, f"{path}.{k}")
    elif isinstance(expected, list):
        require(len(actual) == len(expected), f"{path}: expected {len(expected)} items")
        for index, v in enumerate(expected):
            compare(actual[index], v, f"{path}[{index}]")
    else:
        require(actual == expected, f"{path}: expected {expected!r}, found {actual!r}")


def audit(doc):
    require(isinstance(doc, dict), "archive: expected object")
    fields = {"trace", "cycles", "config", "instructions", "initial", "final", "results",
              "timing", "sequential_check"}
    require(doc.keys() == fields, "archive: incorrect field set")
    cfg, code, initial = doc["config"], doc["instructions"], doc["initial"]
    require(isinstance(cfg, dict) and cfg.keys() == {"add","mul","stations","buses"} and
            all(type(n) is int and n > 0 for n in cfg.values()), "config: invalid parameters")
    require(isinstance(initial, dict) and initial.keys() == {f"R{x}" for x in range(16)} and
            all(type(n) is int and -(2**31) <= n < 2**31 for n in initial.values()),
            "initial: invalid register file")
    require(isinstance(code, list), "instructions: expected list")
    for index, ins in enumerate(code, 1):
        require(isinstance(ins, list) and len(ins) == 4 and all(type(s) is str for s in ins)
                and ins[0] in ("ADD","SUB","MUL") and all(r in initial for r in ins[1:]),
                f"instructions.I{index}: invalid instruction")
    require(isinstance(doc["trace"], list), "trace: expected list")
    n = len(doc["trace"])
    compare(doc["cycles"], n, "cycles")
    final, values = sequential(code, initial)
    for field, val in (("final",final),("results",values),
                       ("sequential_check",dict(final=final, results=values, matched=True))):
        compare(doc[field], val, field)

    # Static use-def chains, independent of issue and writeback order.
    tags = list(values)
    times = doc["timing"]
    require(isinstance(times, dict) and set(tags) == times.keys(), "timing: wrong producers")
    defs, sources, units = {}, {}, {}
    for tag, (op, dst, a, b) in zip(tags, code):
        sources[tag] = [(r, defs.get(r)) for r in (a, b)]
        defs[dst] = tag
        units[tag] = "mul" if op == "MUL" else "add"
        t = times[tag]
        require(isinstance(t, dict) and t.keys() == {"issue","start","finish","write"} and
                all(type(v) is int for v in t.values()), f"timing.{tag}: invalid fields")
        require(1 <= t["issue"] < t["start"] <= t["finish"] < t["write"] <= n,
                f"timing.{tag}: impossible stage order")
        require(t["finish"] == t["start"] + cfg[units[tag]] - 1,
                f"timing.{tag}.finish: incorrect latency")

    by_tag = dict(zip(tags, code))
    compare(n, max((t["write"] for t in times.values()), default=0), "last cycle")
    latest, regs = {}, initial.copy()
    issued_count = 0
    for c, snapshot in enumerate(doc["trace"], 1):
        # Derive membership from time intervals, never decrement a running counter.
        before = [k for k in tags if times[k]["issue"] < c <= times[k]["write"]]
        eligible = [k for k in before if times[k]["finish"] < c]
        winners = eligible[:cfg["buses"]]
        bus = []
        for k in winners:
            _, dst, _, _ = by_tag[k]
            writes = latest.get(dst) == k
            if writes:
                regs[dst] = values[k]
            woke = [f"{other}.{'AB'[j]}" for other in before
                    for j, (_, source) in enumerate(sources[other]) if source == k]
            bus.append(dict(tag=k, value=values[k], dst=dst, wrote=writes, woke=woke))
        declared_writes = [k for k in tags if times[k]["write"] == c]
        compare(declared_writes, winners, f"cycle {c}.write arbitration")

        starts = []
        for unit in ("add", "mul"):
            old = [k for k in before if units[k] == unit]
            if any(times[k]["start"] < c <= times[k]["finish"] for k in old):
                continue
            ready = [k for k in old if times[k]["start"] >= c
                     and all(src is None or times[src]["write"] < c for _,src in sources[k])]
            starts.extend(ready[:1])
        compare([k for k in tags if times[k]["start"] == c],
                sorted(starts, key=lambda k: int(k[1:])), f"cycle {c}.dispatch")
        finishes = [k for k in before if times[k]["finish"] == c]
        issue, stall = None, None
        occupied = [k for k in before if k not in winners]
        if issued_count < len(tags):
            head = tags[issued_count]
            pool = units[head]
            if sum(units[k] == pool for k in occupied) < cfg["stations"]:
                issue = head
                issued_count += 1
                occupied.append(head)
                latest[by_tag[head][1]] = head
            else:
                stall = f"{head}: {pool} stations full"
        compare([k for k in tags if times[k]["issue"] == c], [issue] if issue else [],
                f"cycle {c}.issue")

        stations = []
        for k in occupied:
            t = times[k]
            args = [initial[r] if src is None else values[src] if times[src]["write"] <= c
                    else src for r, src in sources[k]]
            state = "waiting" if c < t["start"] else "running" if c < t["finish"] else "completed"
            op, dst, _, _ = by_tag[k]
            stations.append(dict(tag=k, op=op, dst=dst, args=args, pool=units[k], state=state,
                                 remaining=t["finish"]-c if state=="running" else 0,
                                 result=values[k] if state=="completed" else None))
        owners = {r:k for r,k in latest.items() if times[k]["write"] > c}
        expected = dict(cycle=c, eligible=eligible, bus=bus, start=starts, finish=finishes,
                        issue=issue, stall=stall, stations=stations, owners=owners, regs=regs)
        compare(snapshot, expected, f"cycle {c}")
    return sources


def explain(doc, tag, sources):
    require(tag in sources, f"unknown producer: {tag}")
    t = doc["timing"][tag]
    ready_after = t["issue"]
    op, dst, _, _ = doc["instructions"][int(tag[1:])-1]
    print(f"{tag} {op} → {dst} | issue {t['issue']} · start {t['start']} · "
          f"finish {t['finish']} · write {t['write']}")
    for pos, (reg, src) in enumerate(sources[tag]):
        if src is None:
            detail = f"initial {doc['initial'][reg]}"
        else:
            w = doc["timing"][src]["write"]
            ready_after = max(ready_after, w)
            detail = f"{src}={doc['results'][src]} at write {w}"
        print(f"{'AB'[pos]} {reg} ← {detail}")
    print(f"cycles waiting after issue: operands {ready_after-t['issue']}, "
          f"ready for unit {t['start']-ready_after-1}; "
          f"extra bus wait after finish {t['write']-t['finish']-1}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--tag", help="explain the selected instruction after auditing all cycles")
    args = parser.parse_args()
    try:
        doc = json.loads(args.archive.read_text(encoding="utf-8"))
        sources = audit(doc)
        if args.tag:
            explain(doc, args.tag.upper(), sources)
        print(f"audit OK | {len(sources)} producers | {doc['cycles']} cycles")
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(2, f"audit: {exc}\n")


if __name__ == "__main__":
    main()
