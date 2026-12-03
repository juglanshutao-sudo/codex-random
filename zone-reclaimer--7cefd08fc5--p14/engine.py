"""Sequential-zone, single-sector simulator. All addresses are zero based."""
from dataclasses import dataclass, field


class Refused(Exception):
    def __init__(self, code, **details):
        super().__init__(code)
        self.reason = {"code": code, **details}


def integer(value):
    return type(value) is int


@dataclass
class Zone:
    slots: list = field(default_factory=list)
    state: str = "empty"


class Device:
    def __init__(self, geometry):
        if not isinstance(geometry, dict) or set(geometry) != {"zones", "capacity", "max_open"}:
            raise ValueError("geometry requires zones, capacity, max_open")
        if not all(integer(v) and v >= 1 for v in geometry.values()):
            raise ValueError("geometry fields must be positive integers")
        if geometry["max_open"] > geometry["zones"]:
            raise ValueError("max_open exceeds zone count")
        self.capacity = geometry["capacity"]
        self.limit = geometry["max_open"]
        self.zones = [Zone() for _ in range(geometry["zones"])]
        self.mapping = {}
        self.host = self.copies = self.resets = 0

    def live(self, z):
        return [(i, k, v) for i, (k, v) in enumerate(self.zones[z].slots)
                if self.mapping.get(k) == (z, i)]

    def counters(self):
        physical = self.host + self.copies
        return {"host": self.host, "copied": self.copies, "physical": physical,
                "resets": self.resets, "wa": physical / self.host if self.host else None}

    def snapshot(self):
        zones = []
        for z, zone in enumerate(self.zones):
            slots = [{"key": k, "value": v, "status": "live" if self.mapping.get(k) == (z, i) else "stale"}
                     for i, (k, v) in enumerate(zone.slots)]
            zones.append({"zone": z, "state": zone.state, "wp": len(slots),
                          "slots": slots + [None] * (self.capacity - len(slots))})
        return {"zones": zones, "mapping": {k: list(a) for k, a in sorted(self.mapping.items())},
                "counters": self.counters()}

    def reserve(self, count, exclude=None, target=None):
        """Dry run only. A zone becoming full releases its open budget immediately."""
        wp = [len(z.slots) for z in self.zones]
        state = [z.state for z in self.zones]
        candidates = [target] if target is not None else [z for z in range(len(wp)) if z != exclude]
        raw = sum(self.capacity - wp[z] for z in candidates)
        if raw < count:
            raise Refused("capacity", needed=count, outside_available=raw)
        plan = []
        for _ in range(count):
            usable = [z for z in candidates if state[z] != "full"]
            opened = [z for z in usable if state[z] == "open"]
            if opened:
                z = opened[0]
            elif state.count("open") >= self.limit:
                raise Refused("open_limit", needed=count, reserved_in_plan=len(plan),
                              outside_available=raw, max_open=self.limit,
                              open_zones=[z for z, s in enumerate(state) if s == "open"])
            else:
                z = min(usable, key=lambda i: (state[i] != "closed", i))
            plan.append((z, wp[z]))
            wp[z] += 1
            state[z] = "full" if wp[z] == self.capacity else "open"
        return plan

    def append(self, address, key, value):
        z, offset = address
        zone = self.zones[z]
        assert len(zone.slots) == offset
        zone.slots.append((key, value))
        zone.state = "full" if len(zone.slots) == self.capacity else "open"
        self.mapping[key] = (z, offset)

    def choose(self, policy):
        eligible = [i for i, z in enumerate(self.zones) if z.state in ("closed", "full")]
        if not eligible:
            raise Refused("no_victim", eligible_states=["closed", "full"])
        return min(eligible, key=lambda z: (len(self.live(z)), z)) if policy == "greedy" else eligible[0]

    def apply(self, op, policy):
        if not isinstance(op, dict) or not isinstance(op.get("op"), str):
            raise Refused("invalid_operation", message="object with string op required")
        kind = op["op"]
        fields = {"write": ({"key", "value"}, {"zone"}), "read": ({"key"}, set()),
                  "trim": ({"key"}, set()), "close": ({"zone"}, set()), "clean": (set(), {"zone"})}
        if kind not in fields:
            raise Refused("invalid_operation", message="unknown op")
        required, optional = fields[kind]
        keys = set(op) - {"op"}
        if not required <= keys <= required | optional:
            raise Refused("invalid_operation", message="missing or unrecognized fields")
        key, z = op.get("key"), op.get("zone")
        if "zone" in op and (not integer(z) or not 0 <= z < len(self.zones)):
            raise Refused("invalid_zone")
        if "key" in op and (not isinstance(key, str) or not key):
            raise Refused("invalid_key")
        if kind == "read":
            a = self.mapping.get(key)
            return {"found": a is not None, "address": a,
                    "value": self.zones[a[0]].slots[a[1]][1] if a else None}
        if kind == "trim":
            return {"removed": self.mapping.pop(key, None)}
        if kind == "close":
            if self.zones[z].state != "open":
                raise Refused("not_open", zone=z, state=self.zones[z].state)
            self.zones[z].state = "closed"
            return {"closed": z}
        if kind == "write":
            a, = self.reserve(1, target=z)
            self.append(a, key, op["value"])
            self.host += 1
            return {"address": a}

        victim = z if z is not None else self.choose(policy)
        if self.zones[victim].state == "empty":
            raise Refused("empty_victim", zone=victim)
        live = self.live(victim)
        try:
            reserved = self.reserve(len(live), exclude=victim)
        except Refused as error:
            error.reason["victim"] = victim
            raise
        moves = []
        for (offset, k, value), dest in zip(live, reserved):
            self.append(dest, k, value)
            moves.append({"key": k, "from": (victim, offset), "to": dest})
        self.zones[victim] = Zone()
        self.copies += len(moves)
        self.resets += 1
        return {"victim": victim, "moves": moves}


def validate_trace(trace, policy):
    if policy not in ("greedy", "first"):
        raise ValueError("policy must be greedy or first")
    if not isinstance(trace, dict) or set(trace) != {"geometry", "ops"} or not isinstance(trace["ops"], list):
        raise ValueError("trace requires geometry and an ops array")


def replay(trace, policy="greedy"):
    validate_trace(trace, policy)
    d = Device(trace["geometry"])
    initial = d.snapshot()
    events = []
    for step, op in enumerate(trace["ops"], 1):
        try:
            result = {"ok": True, "result": d.apply(op, policy)}
        except Refused as error:
            result = {"ok": False, "error": error.reason}
        events.append({"step": step, "op": op, **result, "state": d.snapshot()})
    return {"format": 1, "geometry": trace["geometry"], "policy": policy, "initial": initial, "events": events}

def scan(trace, max_extra, policy="greedy"):
    """Run every geometry independently. A passing row executed every operation."""
    validate_trace(trace, policy)
    base = Device(trace["geometry"])
    if not integer(max_extra) or max_extra < 0:
        raise ValueError("max-extra must be a nonnegative integer")
    rows = []
    minimum = None
    for extra in range(max_extra + 1):
        geometry = {**trace["geometry"], "zones": len(base.zones) + extra}
        device = Device(geometry)
        first = None
        refused = 0
        for step, op in enumerate(trace["ops"], 1):
            try:
                device.apply(op, policy)
            except Refused as error:
                refused += 1
                if first is None:
                    first = {"step": step, "op": op, "reason": error.reason,
                             "before": device.counters()}
                    if error.reason["code"] == "capacity":
                        first["missing_slots"] = (error.reason["needed"] -
                                                  error.reason["outside_available"])
        if first is None and minimum is None:
            minimum = extra
        rows.append({"extra": extra, "zones": geometry["zones"], "accepted": len(trace["ops"]) - refused,
                     "refused": refused, "first_failure": first, "counters": device.counters()})
    return {"geometry": trace["geometry"], "policy": policy, "steps": len(trace["ops"]),
            "max_extra": max_extra, "minimum_passing_extra": minimum, "rows": rows}
