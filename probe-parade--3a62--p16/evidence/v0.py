"""Tiny known-answer calculation, independent of the workload player."""
import json

n = 5
slots = [None] * n
for new in (4, 0, 9):
    pos = new % n
    while slots[pos] is not None:
        resident = slots[pos]
        if (pos - new) % n > (pos - resident) % n:
            slots[pos], new = new, resident
        pos = (pos + 1) % n
    slots[pos] = new
assert slots == [9, 0, None, None, 4]
after_insert = slots[:]
hole = 4
slots[hole] = None
for source in (0, 1, 2):
    key = slots[source]
    if key is None or source == key % n:
        break
    slots[hole], slots[source] = key, None
    hole = source
assert slots == [0, None, None, None, 9]
reads = []
for distance in range(n):
    pos = (14 + distance) % n
    reads.append(pos)
    if slots[pos] is None or (pos - slots[pos]) % n < distance:
        break
assert reads == [4, 0]
print(json.dumps(dict(capacity=n, inserted=[4, 0, 9], after_insert=after_insert,
                      delete=4, after_delete=slots, missing=14, read_slots=reads)))
