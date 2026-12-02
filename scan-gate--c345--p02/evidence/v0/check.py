"""V0: 手算对照，历史表以 key % 8 定位，常驻容量为 2。"""
import csv
import sys

keys = [0, 1, 0, 1, 0, 1, 2, 3, 4, 0, 1, 8, 8]
expected_lru = [0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1]
expected_gate = [0, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0]
recent = {"lru": [], "gate": []}
history = [None] * 8
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("request", "key", "lru_hit", "gate_hit"))
for i, key in enumerate(keys):
    hits = []
    for name, resident in recent.items():
        hit = key in resident
        hits.append(int(hit))
        if hit:
            resident.remove(key)
        elif name == "gate":
            slot = key % len(history)
            if history[slot] != key:
                history[slot] = key
                continue
            history[slot] = None
        if len(resident) == 2:
            resident.pop(0)
        resident.append(key)
    assert hits == [expected_lru[i], expected_gate[i]]
    writer.writerow((i + 1, key, *hits))
