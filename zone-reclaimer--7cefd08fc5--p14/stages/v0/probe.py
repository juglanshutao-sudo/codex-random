"""Minimal reservation-before-commit prototype; run directly with Python 3."""
import json

def reclaim(source, dest, mapping, capacity):
    active = [(i, key) for i, key in enumerate(source) if mapping.get(key) == (0, i)]
    if len(active) > capacity - len(dest):
        return False
    for _, key in active:
        mapping[key] = (1, len(dest))
        dest.append(key)
    source.clear()
    return True

def run():
    for cap in [2, 3]:
        source, dest = ["a", "b", "c"], ["c"]
        mapping = {"a": (0, 0), "b": (0, 1), "c": (1, 0)}
        before = json.dumps([source, dest, mapping])
        ok = reclaim(source, dest, mapping, cap)
        assert ok == (cap == 3)
        if ok:
            assert dest == ["c", "a", "b"] and not source
            assert all(dest[i] == key and z == 1 for key, (z, i) in mapping.items())
        else:
            assert before == json.dumps([source, dest, mapping])
        print(json.dumps(dict(capacity=cap, committed=ok, source=source, destination=dest, mapping=mapping)))

if __name__ == "__main__":
    run()
