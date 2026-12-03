"""Single-parity block experiment. Source IDs and wire slots are zero based."""
import argparse
import json
import sys
from dataclasses import dataclass
from functools import reduce
from operator import xor
from pathlib import Path

LAYOUTS = ("contiguous", "round_robin", "shifted")


def integer(value, name, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{name} must be an integer in [{lo}, {hi}]")
    return value


@dataclass(frozen=True)
class Code:
    groups: int
    depth: int
    order: tuple
    inverse: tuple

    @classmethod
    def build(cls, groups, depth, layout):
        integer(groups, "groups", 1, 64)
        integer(depth, "depth", 1, 64)
        if layout not in LAYOUTS:
            raise ValueError(f"layout must be one of {LAYOUTS}")
        order = []
        for t in range(groups * depth):
            row, col = divmod(t, groups)
            if layout == "contiguous":
                source_id = t
            elif layout == "round_robin":
                source_id = col * depth + row
            else:
                source_id = (col + row) % groups * depth + row
            order.append(source_id)
        inverse = [0] * len(order)
        for slot, source_id in enumerate(order):
            inverse[source_id] = slot
        return cls(groups, depth, tuple(order), tuple(inverse))

    def encode(self, source):
        if len(source) != len(self.order):
            raise ValueError("source length must equal groups * depth")
        parity = [reduce(xor, source[i:i + self.depth])
                  for i in range(0, len(source), self.depth)]
        return bytes(source[i] for i in self.order) + bytes(parity)

    def decode(self, observed):
        n = len(self.order)
        if len(observed) != n + self.groups:
            raise ValueError("incorrect received frame length")
        source = [observed[slot] for slot in self.inverse]
        restored = []
        for g in range(self.groups):
            base = g * self.depth
            data = source[base:base + self.depth]
            parity = observed[n + g]
            if parity is not None and data.count(None) == 1:
                idx = base + data.index(None)
                source[idx] = reduce(xor, (v for v in data if v is not None), parity)
                restored.append(idx)
        return source, restored


def erase(frame, slots):
    obs = list(frame)
    for slot in slots:
        obs[slot] = None
    return obs


def burst_mask(start, distance, first, second, limit):
    integer(first, "first", 1, limit)
    integer(second, "second", 1, limit)
    integer(distance, "distance", first, limit - second)
    integer(start, "start", 0, limit - distance - second)
    return tuple(range(start, start + first)) + tuple(range(start + distance, start + distance + second))


def only_keys(obj, allowed, description):
    if not isinstance(obj, dict) or set(obj) != set(allowed):
        raise ValueError(f"{description} requires exactly {', '.join(allowed)}")


def group_certificates(code, observed):
    """A sparse XOR kernel basis explains precisely what the receiver cannot identify."""
    result = []
    for group in range(code.groups):
        start = group * code.depth
        missing = [i for i in range(start, start + code.depth) if observed[code.inverse[i]] is None]
        parity_slot = len(code.order) + group
        has_parity = observed[parity_slot] is not None
        # Free assignments are arbitrary bytes. If a parity equation survives,
        # each free variable must toggle the pivot as well to preserve that equation.
        if has_parity and missing:
            basis = [[missing[0], i] for i in missing[1:]]
        else:
            basis = [[i] for i in missing]
        result.append({
            "group": group, "missing_source_ids": missing,
            "parity_slot": parity_slot, "parity_received": has_parity,
            "free_bytes": len(basis), "toggle_basis": basis,
            "undetermined_source_ids": sorted({i for vector in basis for i in vector}),
        })
    return result


def replay(config):
    if not isinstance(config, dict):
        raise ValueError("configuration must be an object")
    geometry = "bursts" if "bursts" in config else "erased_slots"
    only_keys(config, ("groups", "depth", "source_hex", geometry), "configuration")
    groups = integer(config["groups"], "groups", 1, 64)
    depth = integer(config["depth"], "depth", 1, 64)
    n = groups * depth
    if not isinstance(config["source_hex"], str):
        raise ValueError("source_hex must be a hexadecimal string")
    source = bytes.fromhex(config["source_hex"])
    if len(source) != n:
        raise ValueError("source_hex must encode exactly groups * depth bytes")
    if geometry == "bursts":
        b = config["bursts"]
        only_keys(b, ("scope", "start", "distance", "first", "second"), "bursts")
        if b["scope"] not in ("data", "frame"):
            raise ValueError("scope must be data or frame")
        mask = burst_mask(b["start"], b["distance"], b["first"], b["second"],
                          n if b["scope"] == "data" else n + groups)
    else:
        slots = config["erased_slots"]
        if not isinstance(slots, list):
            raise ValueError("erased_slots must be an array")
        mask = sorted(integer(i, "slot", 0, n + groups - 1) for i in slots)
        if len(set(mask)) != len(mask):
            raise ValueError("duplicate erased slot")
    result = {"config": config, "erased_slots": list(mask), "layouts": {}}
    for layout in LAYOUTS:
        code = Code.build(groups, depth, layout)
        received = erase(code.encode(source), mask)
        data, restored = code.decode(received)
        unknown = [i for i, v in enumerate(data) if v is None]
        if any(v != source[i] for i, v in enumerate(data) if v is not None):
            raise ArithmeticError("recovered data disagree with source")
        result["layouts"][layout] = {
            "group_certificates": group_certificates(code, received),
            "wire_data_source_ids": code.order, "observed_wire_bytes": received,
            "decoded_source_bytes": data, "recovered_source_ids": restored,
            "unknown_source_ids": unknown,
            "erased_data_by_group": [sum(received[code.inverse[g * depth + j]] is None
                                         for j in range(depth)) for g in range(groups)],
            "received_parity": received[n:],
        }
    return result


def main():
    parser = argparse.ArgumentParser(description="Replay two packet erasures or regenerate the published study.")
    subs = parser.add_subparsers(dest="operation", required=True)
    cmd = subs.add_parser("replay", help="decode a JSON case in three equal-cost layouts")
    cmd.add_argument("case", type=Path)
    cmd = subs.add_parser("study", help="write the finite experiment, tables and figure")
    cmd.add_argument("directory", type=Path)
    cmd = subs.add_parser("stream", help="sweep every starting phase across independent frame boundaries")
    cmd.add_argument("directory", type=Path)
    for name, default in (("groups", 6), ("depth", 4), ("width", 2), ("distance", 6)):
        cmd.add_argument("--" + name, type=int, default=default)
    args = parser.parse_args()
    try:
        if args.operation == "stream":
            from stream import run
            rows = run(args.groups, args.depth, args.width, args.distance, args.directory)
            print("layout region phases failed unknown_sum")
            for row in rows:
                print(*row)
        elif args.operation == "study":
            from study import run
            run(args.directory)
        else:
            print(json.dumps(replay(json.loads(args.case.read_text())), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
