"""Independent dictionary readback plus exact and rejected transaction checks."""
import json
import random
from pathlib import Path
from engine import Device, Refused, replay
from zone import load

BASE = Path(__file__).parent
def trace(name):
    return load(BASE / "examples" / (name + ".json"))

def canonical(device):
    return json.dumps(device.snapshot(), sort_keys=True, separators=(",", ":"))

def check_examples():
    assert Device({"zones":1, "capacity":2, "max_open":1}).counters()["wa"] is None
    e = replay(trace("exact-fit"))["events"]
    assert e[4]["result"]["moves"] == [
        {"key":"A", "from":(0, 0), "to":(1, 1)}, {"key":"B","from":(0, 1),"to":(1, 2)}]
    assert e[5]["result"]["value"] == "v2"
    assert e[-1]["state"]["counters"] == {"host":4,"copied":2,"physical":6,"wa":1.5,"resets":1}
    bad = trace("exact-fit")
    bad["ops"].insert(4, {"op":"write","key":"D","value":"D"})
    e = replay(bad)["events"]
    assert e[5]["error"]["code"] == "capacity" and e[5]["error"]["outside_available"] == 1
    assert json.dumps(e[5]["state"]) == json.dumps(e[4]["state"])
    e = replay(trace("open-limit"))["events"]
    assert [e[i]["error"]["code"] for i in (1, 2)] == ["open_limit","open_limit"]
    assert e[1]["error"]["outside_available"] == 3 and e[0]["state"] == e[2]["state"]
    assert e[-1]["result"]["value"] == 10
    for policy, target in [("first",3), ("greedy",1)]:
        e = replay(trace("diverging"), policy)["events"]
        assert e[-1]["state"]["counters"]["copied"] == target
        assert e[13]["result"]["value"] == "H0" and e[-1]["result"]["found"] is False
    d = Device({"zones":1, "capacity":1, "max_open":1})
    d.apply({"op":"write", "key":"x", "value":None}, "first")
    assert d.apply({"op":"read", "key":"x"}, "first")["found"]
    d.apply({"op":"trim", "key":"x"}, "first")
    assert d.apply({"op":"clean", "zone":0}, "first")["moves"] == [] and d.zones[0].state == "empty"

def fuzz(seed):
    rng = random.Random(seed)
    d = Device({"zones":4, "capacity":3, "max_open":2})
    model, accepted, refused = {}, 0, 0
    keys = list("abcdefgh")
    for i in range(150):
        key = rng.choice(keys)
        kind = rng.choice(["write","write","write","read","trim","close","clean"])
        op = {"op":kind}
        if kind in ("write","read","trim"):
            op["key"] = key
        if kind == "write":
            op["value"] = [seed,i,None]
        if kind == "close" or kind in ("clean","write") and rng.choice([True, False]):
            op["zone"] = rng.randrange(4)
        before = canonical(d)
        try:
            result = d.apply(op, rng.choice(["first","greedy"]))
        except Refused:
            assert canonical(d) == before, (seed,i,op)
            refused += 1
        else:
            accepted += 1
            if kind == "write":
                model[key] = op["value"]
            if kind == "trim":
                model.pop(key, None)
            if kind == "clean":
                assert all(m["from"][0] != m["to"][0] for m in result["moves"])
        for k in keys:
            r = d.apply({"op":"read","key":k}, "first")
            assert r["found"] == (k in model) and r["value"] == model.get(k), (seed,i,op)
        assert sum(z.state == "open" for z in d.zones) <= d.limit
        assert sum(len(d.live(j)) for j in range(len(d.zones))) == len(model)
        assert all(len(z.slots)<=d.capacity for z in d.zones)
    return accepted, refused

if __name__ == "__main__":
    check_examples()
    counts = [fuzz(seed) for seed in range(20)]
    print("PASS exact-fit, rejected clean byte equality, open-budget failure, zero-copy, null read, divergent policies")
    print(f"PASS 20 seeds × 150 ops; {sum(a for a,b in counts)} accepted, {sum(b for a,b in counts)} rejected; 24000 logical readbacks")
