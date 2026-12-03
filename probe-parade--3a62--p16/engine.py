"""Fixed-capacity open-addressing tables. One slot read is one probe."""
from dataclasses import dataclass, field


class FormatError(ValueError):
    pass


def capacity_ok(n):
    if type(n) is not int or not 1 <= n <= 4096:
        raise FormatError("capacity must be an integer in [1, 4096]")
    return n


@dataclass
class Trace:
    enabled: bool = False
    reads: int = 0
    writes: int = 0
    events: list = field(default_factory=list)

    def note(self, action, **details):
        if self.enabled:
            self.events.append({"action": action, **details})


class Table:
    def __init__(self, capacity, policy):
        self.n = capacity_ok(capacity)
        if policy not in ("robin", "linear"):
            raise FormatError("unknown table policy")
        self.policy = policy
        self.slots = [None] * self.n
        self.size = 0

    def distance(self, key, pos):
        return (pos - key) % self.n

    def _read(self, pos, trace, phase, key=None):
        resident = self.slots[pos]
        trace.reads += 1
        if trace.enabled:
            trace.note("read", phase=phase, slot=pos, key=key,
                       distance=None if key is None else self.distance(key, pos),
                       resident=None if resident is None else resident[0],
                       dib=None if resident is None else self.distance(resident[0], pos))
        return resident

    def _write(self, pos, entry, trace, action, **details):
        self.slots[pos] = entry
        trace.writes += 1
        if trace.enabled:
            trace.note(action, slot=pos, key=None if entry is None else entry[0], **details)

    def _search(self, key, trace):
        for d in range(self.n):
            pos = (key + d) % self.n
            resident = self._read(pos, trace, "find", key)
            if resident is None:
                trace.note("empty-stop", slot=pos)
                return None
            if resident[0] == key:
                trace.note("found", slot=pos)
                return pos, resident
            if self.policy == "robin" and self.distance(resident[0], pos) < d:
                trace.note("early-stop", slot=pos)
                return None
        trace.note("full-circle")
        return None

    def _put(self, key, value, trace):
        if self.size == self.n:
            found = self._search(key, trace)
            if found is None:
                return ("full", None)
            pos, resident = found
            old = resident[1]
            self._write(pos, (key, value), trace, "update")
            return ("updated", old)

        carried = (key, value)
        for step in range(self.n):
            pos = (key + step) % self.n
            resident = self._read(pos, trace, "insert", carried[0])
            if resident is None:
                self._write(pos, carried, trace, "place")
                self.size += 1
                return ("inserted", None)
            if resident[0] == key:
                old = resident[1]
                self._write(pos, (key, value), trace, "update")
                return ("updated", old)
            if (self.policy == "robin" and
                    self.distance(carried[0], pos) > self.distance(resident[0], pos)):
                self._write(pos, carried, trace, "steal", evicted=resident[0])
                carried = resident
        raise RuntimeError("free slot unreachable during insertion")

    def _close_gap(self, hole, trace):
        # 'hole' is logical until the final clear. Copies never read the origin
        # twice, even when deletion begins in a completely full ring.
        pos = hole
        for _ in range(self.n - 1):
            pos = (pos + 1) % self.n
            resident = self._read(pos, trace, "repair")
            if resident is None:
                trace.note("empty-stop", slot=pos)
                break
            dib = self.distance(resident[0], pos)
            if self.policy == "robin" and dib == 0:
                trace.note("home-stop", slot=pos)
                break
            if self.distance(resident[0], hole) < dib:
                self._write(hole, resident, trace, "shift", source=pos)
                hole = pos
            else:
                trace.note("keep", slot=pos)
        else:
            trace.note("ring-limit")
        self._write(hole, None, trace, "clear")

    def apply(self, op, trace):
        action, key = op["op"], op["key"]
        if action not in ("put", "get", "del"):
            raise FormatError("unknown operation")
        if action == "put":
            return self._put(key, op["value"], trace)
        found = self._search(key, trace)
        if found is None:
            return ("missing", None)
        pos, resident = found
        old = resident[1]
        if action == "get":
            return ("hit", old)
        self._close_gap(pos, trace)
        self.size -= 1
        return ("deleted", old)

    def image(self):
        return [None if row is None else
                {"key": row[0], "value": row[1], "dib": self.distance(row[0], i)}
                for i, row in enumerate(self.slots)]

    @classmethod
    def restore(cls, capacity, policy, image):
        table = cls(capacity, policy)
        if not isinstance(image, list) or len(image) != capacity:
            raise FormatError(f"{policy}: slot array length must match capacity")
        keys = set()
        for pos, row in enumerate(image):
            if row is None:
                continue
            prefix = f"{policy} slot {pos}"
            if (not isinstance(row, dict) or set(row) != {"key", "value", "dib"}
                    or type(row["key"]) is not int or type(row["value"]) is not str
                    or type(row["dib"]) is not int):
                raise FormatError(f"{prefix}: expected key, text value and integer dib")
            key = row["key"]
            if key in keys or table.distance(key, pos) != row["dib"]:
                raise FormatError(f"{prefix}: duplicate key or incorrect displacement")
            keys.add(key)
            table.slots[pos] = (key, row["value"])
        table.size = len(keys)
        # Independent path witness: each earlier bucket must permit the
        # search to continue. A simple sort-by-DIB test would be incorrect.
        crossed = bytearray(capacity)
        for target, row in enumerate(table.slots):
            if row is None:
                continue
            key = row[0]
            for d in range(table.distance(key, target)):
                pos = (key + d) % capacity
                crossed[pos] = 1
                before = table.slots[pos]
                if before is None or (policy == "robin" and table.distance(before[0], pos) < d):
                    raise FormatError(f"{policy}: key {key} at {target} unreachable past {pos}")
        # The insertion that consumed the last empty slot ended there. No
        # existing search path crossed the edge leaving it, and that insertion
        # could not extend a path beyond it. Full-table updates preserve it.
        if table.size == capacity and all(crossed):
            raise FormatError(
                f"{policy}: full-ring cycle: paths cover every edge from slot 0 "
                f"around slot {capacity - 1} back to 0; no cut after the last insertion"
            )
        return table


def oracle_apply(model, capacity, op):
    key = op["key"]
    exists = key in model
    old = model.get(key)
    if op["op"] == "get":
        return ("hit" if exists else "missing", old)
    if op["op"] == "del":
        if exists:
            del model[key]
        return ("deleted" if exists else "missing", old)
    if not exists and len(model) == capacity:
        return ("full", None)
    model[key] = op["value"]
    return ("updated" if exists else "inserted", old)
