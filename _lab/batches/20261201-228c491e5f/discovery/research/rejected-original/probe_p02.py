"""Discovery only. Quantify LRU eviction and a clairvoyant bound on a tiny trace."""
import json


def replay(trace, capacity, offline):
    resident = []
    hits = []
    for pos, (phase, page) in enumerate(trace):
        hit = page in resident
        hits.append((phase, hit))
        if hit:
            resident.remove(page)
        elif len(resident) == capacity:
            future = [p for _, p in trace[pos + 1:]]
            victim = max(resident, key=lambda x: future.index(x) if x in future else len(future)) if offline else resident[0]
            resident.remove(victim)
        resident.append(page)
    return {phase: [sum(hit for p, hit in hits if p == phase), sum(p == phase for p, _ in hits)]
            for phase in dict.fromkeys(p for p, _ in hits)}


phases = [("warm", list(range(6)) * 4), ("scan", list(range(20, 44))),
          ("revisit", list(range(6)) * 2), ("migrate", list(range(60, 66)) * 2)]
trace = [(label, item) for label, items in phases for item in items]
print(json.dumps({name: replay(trace, 8, offline) for name, offline in (("LRU", False), ("offline_MIN", True))}, indent=2))
