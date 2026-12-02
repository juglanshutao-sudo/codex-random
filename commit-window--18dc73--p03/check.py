"""Audit checked-in request/batch output against the original CSVs and V0 fixture."""
from bisect import bisect_right
import csv
import gzip
from itertools import groupby
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from commit_window import Policy, load_trace, replay
from experiment import run


ROOT = Path(__file__).resolve().parent


def keyed(row):
    return row["trace"], int(row["setup_us"]), row["policy"]


def groups(path):
    with gzip.open(path, "rt", newline="") as stream:
        return {key: list(group) for key, group in groupby(csv.DictReader(stream), keyed)}


def audit():
    raw = ROOT / "results"
    batches = groups(raw / "batches.csv.gz")
    confirms = groups(raw / "requests.csv.gz")
    with (raw / "matrix.csv").open() as stream:
        matrix = {keyed(r): r for r in csv.DictReader(stream)}
    assert set(matrix) == set(batches) == set(confirms) and len(matrix) == 72
    total = 0
    for key, m in matrix.items():
        name, cost, policy = key
        trace = load_trace(ROOT / "data" / f"{name}.csv")
        arrivals = [r.arrival_us for r in trace]
        bs, cs = batches[key], confirms[key]
        assert [c["request_id"] for c in cs] == [r.request_id for r in trace]
        assert len(bs) == int(m["flushes"]) and len(cs) == int(m["requests"])
        prev = 0
        head = 0
        latencies = []
        for b in bs:
            start, end = int(b["start_us"]), int(b["ack_us"])
            assert prev <= start <= end
            group_size = int(b["size"])
            assert 1 <= group_size <= (1 if policy == "single" else 8)
            members = cs[head:head + group_size]
            assert members[0]["request_id"] == b["first_request"]
            assert members[-1]["request_id"] == b["last_request"]
            units = sum(int(c["records"]) for c in members)
            assert int(b["records"]) == units and end-start == cost + 12*units
            assert int(b["queued_before_dispatch"]) == bisect_right(arrivals, start) - head
            for j, c in enumerate(members, head):
                r = trace[j]
                assert (int(c["records"]), int(c["arrival_us"])) == (r.records, r.arrival_us)
                assert (c["batch"], int(c["start_us"]), int(c["ack_us"])) == (b["batch"], start, end)
                assert r.arrival_us <= start
                latency = int(c["latency_us"])
                busy, idle, service = (int(c[k]) for k in ("busy_wait_us", "idle_wait_us", "service_us"))
                assert min(busy, idle, service) >= 0
                assert latency == end-r.arrival_us == busy+idle+service
                latencies.append(latency)
            head += group_size
            prev = end
        assert head == len(trace)
        # Index from the sorted tail independently of the simulator's ceiling formula.
        assert int(m["p99_us"]) == sorted(latencies, reverse=True)[len(latencies)//100]
        total += len(cs)
    hand = load_trace(ROOT / "data" / "hand.csv")
    fixture = json.loads((ROOT / "evidence" / "v0.json").read_text())
    for policy, expected in [(Policy("count", 4), "count4"), (Policy("deadline", 4, 60), "deadline60_count4")]:
        bs, cs = replay(hand, policy, 100, 10, 1000)
        assert len(bs) == fixture[expected]["flushes"]
        assert [c.latency_us for c in cs] == fixture[expected]["latencies_us"]
    with TemporaryDirectory() as folder:
        output = Path(folder)
        run(output)
        outputs = [p for p in output.rglob("*") if p.is_file()]
        for p in outputs:
            assert p.read_bytes() == (ROOT / p.relative_to(output)).read_bytes(), p
    print(f"Audited {len(matrix)} cells, {total} confirmations, two manual traces; "
          f"all {len(outputs)} regenerated artifacts byte-identical.")


if __name__ == "__main__":
    audit()
