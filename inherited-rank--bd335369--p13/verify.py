"""Recheck archived records, constructed boundaries, and reproducible generated scripts."""
import copy
import random
from pathlib import Path
from script_io import read_json, validate
from oracle import check
from rank import bundle, encoded


def task(name, arrival, priority, *ops):
    return dict(id=name, arrival=arrival, priority=priority, script=list(ops))


def exercise(*jobs):
    result = bundle(dict(title="verification fixture", jobs=list(jobs)))
    check(result)
    return result


def failures(fn):
    try:
        fn()
    except ValueError:
        return True
    raise AssertionError("defective input or altered trace passed")


def article_traces():
    out = {}
    for path in sorted(Path("examples").glob("*.json")):
        candidate = bundle(read_json(path))
        archive = read_json(Path("evidence", path.stem + ".replay.json"))
        assert encoded(candidate) == encoded(archive), path
        counts = check(archive)
        print(path.stem, counts, archive["on"]["status"])
        out[path.stem] = archive
    return out


def cpu(trace):
    return "".join(f["job"] for f in trace["frames"] if f["event"] == "cpu")


def constructed(archives):
    c = archives["classic"]
    assert (cpu(c["off"]), cpu(c["on"])) == ("LMMMMLLLH", "LLLLHMMMM")
    assert (c["off"]["blocks"][0]["end"], c["on"]["blocks"][0]["end"]) == (8, 4)
    n = archives["pintos-nest"]["on"]
    drops = [(f["t"], f["effective"]["L"], f["effective"]["M"]) for f in n["frames"]
             if f["event"] == "unlock" and f["handoff"]]
    assert drops == [(4, 1, 9), (6, 1, 5)]
    m = archives["pintos-multiple2"]["on"]
    assert [(f["lock"], f["effective"]["main"]) for f in m["frames"]
            if f["event"] == "unlock" and f["job"] == "main"] == [("A", 36), ("B", 31)]
    assert archives["cycle"]["on"]["cycle"] == [["L", "B", "H"], ["H", "A", "L"]]
    assert archives["recursive"]["on"]["frames"][-1]["reason"] == "recursive-lock"
    err = exercise(task("J", 0, 0, ["unlock", "A"]))
    assert err["on"]["frames"][-1]["reason"] == "unlock-unowned"
    err = exercise(task("J", 0, 0, ["lock", "A"]))
    assert err["on"]["frames"][-1]["reason"] == "exit-holding"
    tied = exercise(task("b", 3, -2, ["cpu", 1]), task("a", 3, -2, ["cpu", 1]))
    assert cpu(tied["on"]) == "ab"
    assert tied["on"]["frames"][0]["end"] == 3
    # At t=1 w blocks; at t=2 a higher priority donor v blocks. v receives A first.
    # w is still queued and its edge is redirected to v.
    good = exercise(task("L", 0, 0, ["lock", "A"], ["cpu", 3], ["unlock", "A"]),
                    task("w", 1, 2, ["lock", "A"], ["cpu", 1], ["unlock", "A"]),
                    task("v", 2, 3, ["lock", "A"], ["cpu", 1], ["unlock", "A"]))
    hand = next(f for f in good["on"]["frames"] if f["event"] == "unlock")
    assert hand["handoff"] == "v" and hand["chains"]["w"] == [["w", "A", "v"]]
    # Seven edges, static priorities and staggered arrivals mirror Pintos's chain depth.
    jobs = [task("T0", 0, 0, ["lock", "K0"], ["cpu", 8], ["unlock", "K0"])]
    for i in range(1, 8):
        prev, own = "K" + str(i - 1), "K" + str(i)
        script = [["lock", prev], ["cpu", 1], ["unlock", prev]]
        if i < 7:
            script = [["lock", own]] + script + [["unlock", own]]
        jobs.append(task("T" + str(i), i, 3 * i, *script))
    deep = exercise(*jobs)
    edge = next(f for f in deep["on"]["frames"] if f["event"] == "block" and f["job"] == "T7")
    assert len(edge["path"]) == 7 and edge["effective"]["T0"] == 21
    print("hand expectations: CPU schedules, blocking endpoints, two-stage revocation, survivor,",
          "handoff retargeting, seven-hop donation, cycle, error, tie and idle OK")


def generated():
    seed = 20261202
    rng = random.Random(seed)
    counts = dict(complete=0, cycle=0)
    frame_count = 0
    for _ in range(160):
        jobs = []
        for i in range(rng.randint(1, 6)):
            locks = rng.sample(["A", "B", "C"], rng.randint(1, 3))
            script = []
            for lock in locks:
                script.extend([["lock", lock], ["cpu", rng.randint(1, 3)]])
            rng.shuffle(locks)
            script.extend([["unlock", lock] for lock in locks])
            jobs.append(task("T" + str(i), rng.randint(0, 8), rng.randint(-1, 6), *script))
        rng.shuffle(jobs)
        record = exercise(*jobs)
        for mode in ("off", "on"):
            counts[record[mode]["status"]] += 1
            frame_count += len(record[mode]["frames"])
    print("generated seed", seed, "160 scripts / 320 schedules,", counts, "frames", frame_count)


def mutations(archives):
    original = archives["pintos-nest"]
    edits = (
        lambda f: f["effective"].update(L=0),
        lambda f: f["owner"].update(A="H"),
        lambda f: f["wait"].update(H="A"),
        lambda f: f["path"].pop(),
        lambda f: f["chains"].clear(),
        lambda f: f.update(t=False),
        lambda f: f.update(job="L"),
    )
    for edit in edits:
        bad = copy.deepcopy(original)
        f = next(f for f in bad["on"]["frames"] if f["event"] == "block" and f["t"] == 2)
        edit(f)
        failures(lambda: check(bad))
    bad = copy.deepcopy(original)
    bad["on"]["frames"].pop()
    failures(lambda: check(bad))
    for op in (["cpu", True], ["cpu", 0], ["lock", None], ["lock", "A B"], ["sleep", 2]):
        failures(lambda: validate(dict(title="bad", jobs=[task("J", 0, 1, op)])))
    print("8 altered records and 5 malformed instructions rejected")


if __name__ == "__main__":
    archives = article_traces()
    constructed(archives)
    generated()
    mutations(archives)
