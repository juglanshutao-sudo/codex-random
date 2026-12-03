"""Compare compact scan records with full physical replays and hand-counted traces."""
import random
from engine import replay, scan
from verify import trace

def compare(doc, extra, policy):
    result = scan(doc, extra, policy)
    for row in result["rows"]:
        geom = {**doc["geometry"], "zones": doc["geometry"]["zones"] + row["extra"]}
        full = replay({**doc, "geometry": geom}, policy)
        failed = [e for e in full["events"] if not e["ok"]]
        assert row["refused"] == len(failed)
        assert row["accepted"] + row["refused"] == len(doc["ops"])
        assert row["counters"] == (full["events"][-1]["state"] if full["events"] else full["initial"])["counters"]
        first = row["first_failure"]
        if not failed:
            assert first is None
        else:
            e = failed[0]
            assert (first["step"],first["op"],first["reason"]) == (e["step"],e["op"],e["error"])
            before = full["initial"] if e["step"] == 1 else full["events"][e["step"]-2]["state"]
            assert first["before"] == before["counters"]
    passing = [row["extra"] for row in result["rows"] if row["refused"] == 0]
    assert result["minimum_passing_extra"] == (min(passing) if passing else None)
    return result

def check():
    cap = compare(trace("spare-scan"), 3, "first")
    assert cap["minimum_passing_extra"] == 1
    assert cap["rows"][0]["first_failure"]["step"] == 8 and cap["rows"][0]["first_failure"]["missing_slots"] == 2
    assert [r["counters"]["copied"] for r in cap["rows"]] == [0,2,2,2]
    lock = compare(trace("open-limit"), 4, "greedy")
    assert lock["minimum_passing_extra"] is None
    for row in lock["rows"]:
        first = row["first_failure"]
        assert first["step"] == 2 and first["reason"]["code"] == "open_limit"
        assert first["reason"]["open_zones"] == [0]
    assert compare({**trace("spare-scan"),"ops":[]},0,"greedy")["minimum_passing_extra"] == 0
    for seed in range(15):
        rng = random.Random(seed)
        ops = []
        for i in range(35):
            kind = rng.choice(["write","trim","close","clean"])
            op = {"op":kind}
            if kind in ("write","trim"):
                op["key"] = rng.choice(list("ABCD"))
            if kind == "write":
                op["value"] = i
            if kind == "close" or rng.random()<.25 and kind in ("clean","write"):
                op["zone"] = rng.randrange(5)
            ops.append(op)
        for policy in ("first","greedy"):
            compare({"geometry":{"zones":2,"capacity":3,"max_open":1},"ops":ops},3,policy)
    print("PASS 120 seeded geometry/policy rows cross-checked against full snapshots")
    print("PASS capacity first refusal step 8, deficit 2, minimum +1; open-limit step 2, none through +4; empty queue minimum +0")

if __name__ == "__main__":
    check()
