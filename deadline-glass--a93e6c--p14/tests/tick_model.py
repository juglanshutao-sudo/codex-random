"""V0 paper-grid model. No imports from the simulator; bounded verification only."""
from collections import Counter


def run(spec, policy):
    tasks = spec["tasks"]
    jobs = {}
    cpu = []
    misses = {}
    # Construct all releases in advance, separately from the per-tick sweeps.
    for task in tasks:
        for n, start in enumerate(range(task.get("offset", 0), spec["horizon"], task["period"]), 1):
            name = f"{task['id']}#{n}"
            jobs[name] = dict(task=task["id"], start=start, due=start+task["deadline"],
                              priority=task["priority"], left=task["execution"], finish=None)
    for t in range(spec["horizon"] + 1):
        ready = [(name, j) for name, j in jobs.items() if j["start"] <= t and j["left"]]
        for name, j in ready:
            if j["due"] == t:
                misses[name] = (t, j["left"])
        if t == spec["horizon"]:
            break
        if not ready:
            cpu.append(None)
            continue
        # Stable sorting explicitly models the three levels of selection.
        ready.sort(key=lambda pair: pair[1]["task"])
        ready.sort(key=lambda pair: pair[1]["start"])
        ready.sort(key=lambda pair: pair[1]["due" if policy == "edf" else "priority"])
        name, j = ready[0]
        cpu.append(name)
        j["left"] -= 1
        if not j["left"]:
            j["finish"] = t + 1
    return cpu, jobs, misses


if __name__ == "__main__":
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for filename, pol in [("uppsala", "edf"), ("uppsala", "fp"), ("dresden", "edf")]:
        spec = json.loads((root / "examples" / (filename + ".json")).read_text())
        cpu, jobs, misses = run(spec, pol)
        first = sorted((t, name, left) for name, (t, left) in misses.items())[:1]
        print(filename, pol, "first_miss", first, "idle", Counter(cpu)[None])
        print("ticks 0..11", " ".join(x or "idle" for x in cpu[:12]))
        if filename == "uppsala":
            assert first == ([(7, "B#1", 1)] if pol == "fp" else [])
            assert jobs["B#1"]["finish"] == (8 if pol == "fp" else 6)
        else:
            assert cpu == ["T2#1", "T3#1", "T1#1", "T1#1", "T2#2", "T3#2",
                           "T2#3", "T1#2", "T1#2", "T3#3", "T2#4", None]
            assert not misses
    print("PASS V0 paper predictions")
