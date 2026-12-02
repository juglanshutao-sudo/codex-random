"""Replay observed-remove sets with full-state messages and durable replica identities."""
import argparse
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field
import fcntl
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def name(value):
    require(isinstance(value, str) and value.strip() and value.isprintable(), "invalid name")
    return value


def fields(value, *keys):
    require(isinstance(value, dict) and set(value) == set(keys), f"expected fields {keys}")


@dataclass(eq=True)
class State:
    clock: dict = field(default_factory=dict)
    live: dict = field(default_factory=dict)

    def add(self, writer, key):
        count = self.clock.get(writer, 0) + 1
        return State({**self.clock, writer: count}, {**self.live, key: frozenset({(writer, count)})})

    def remove(self, key):
        return State(self.clock, {k: dots for k, dots in self.live.items() if k != key})

    def join(self, other):
        clock = {a: max(self.clock.get(a, 0), other.clock.get(a, 0))
                 for a in self.clock.keys() | other.clock.keys()}
        live = {}
        for key in self.live.keys() | other.live.keys():
            left = self.live.get(key, frozenset())
            right = other.live.get(key, frozenset())
            retained = left & right
            retained |= {(a, n) for a, n in left if n > other.clock.get(a, 0)}
            retained |= {(a, n) for a, n in right if n > self.clock.get(a, 0)}
            if retained:
                live[key] = retained
        return State(clock, live)

    def pack(self):
        return {"clock": dict(sorted(self.clock.items())),
                "live": {k: [list(d) for d in sorted(v)] for k, v in sorted(self.live.items())}}

    @classmethod
    def unpack(cls, value, actors):
        fields(value, "clock", "live")
        clock, raw = value["clock"], value["live"]
        require(isinstance(clock, dict) and isinstance(raw, dict), "invalid state map")
        for actor, limit in clock.items():
            require(actor in actors and type(limit) is int and limit > 0, "invalid clock entry")
        live = {}
        used = set()
        for key, dots in raw.items():
            name(key)
            require(isinstance(dots, list) and dots, "empty or invalid live dot list")
            writers = set()
            valid = set()
            for pair in dots:
                require(isinstance(pair, list) and len(pair) == 2, "invalid dot")
                actor, n = pair
                require(isinstance(actor, str) and type(n) is int and 0 < n <= clock.get(actor, 0),
                        "dot outside its clock")
                require(actor not in writers and (actor, n) not in used, "duplicate dot or writer")
                writers.add(actor)
                used.add((actor, n))
                valid.add((actor, n))
            live[key] = frozenset(valid)
        return cls(dict(clock), live)


def dot_rows(state):
    return {(k, a, n) for k, dots in state.live.items() for a, n in dots}


class Orchard:
    def __init__(self):
        self.nodes = {}
        self.parked = set()
        self.messages = {}

    def replica_records(self):
        return {a: {"parked": a in self.parked, "state": s.pack()}
                for a, s in sorted(self.nodes.items())}

    def pack(self):
        # Keep the public JSON trace and show output readable and backwards compatible.
        return {"schema": "dot-orchard/1", "replicas": self.replica_records(),
                "messages": {k: s.pack() for k, s in sorted(self.messages.items())}}

    def checkpoint(self):
        snapshots, labels = [], {}
        by_identity, by_value = {}, {}
        for label, state in sorted(self.messages.items()):
            identity = id(state)
            if identity not in by_identity:
                # A join may construct a different object with the same clock and live dots.
                value = (frozenset(state.clock.items()), frozenset(state.live.items()))
                if value not in by_value:
                    by_value[value] = len(snapshots)
                    snapshots.append(state.pack())
                by_identity[identity] = by_value[value]
            labels[label] = by_identity[identity]
        return {"schema": "dot-orchard/2", "replicas": self.replica_records(),
                "snapshots": snapshots, "messages": labels}

    @classmethod
    def unpack(cls, data):
        require(isinstance(data, dict) and data.get("schema") in ("dot-orchard/1", "dot-orchard/2"),
                "unknown checkpoint schema")
        pooled = data["schema"] == "dot-orchard/2"
        if pooled:
            fields(data, "schema", "replicas", "messages", "snapshots")
            require(isinstance(data["snapshots"], list), "invalid snapshot table")
        else:
            fields(data, "schema", "replicas", "messages")
        nodes, messages = data["replicas"], data["messages"]
        require(isinstance(nodes, dict) and nodes and isinstance(messages, dict), "invalid checkpoint maps")
        orchard = cls()
        for actor, spec in nodes.items():
            name(actor)
            fields(spec, "parked", "state")
            require(type(spec["parked"]) is bool, "invalid parked flag")
            if spec["parked"]:
                orchard.parked.add(actor)
            orchard.nodes[actor] = State.unpack(spec["state"], nodes)
        if pooled:
            saved_states = [State.unpack(raw, nodes) for raw in data["snapshots"]]
            for label, index in messages.items():
                require(type(index) is int and 0 <= index < len(saved_states), "invalid snapshot reference")
                orchard.messages[name(label)] = saved_states[index]
        else:
            orchard.messages = {name(label): State.unpack(raw, nodes) for label, raw in messages.items()}
            saved_states = orchard.messages.values()
        owners = {}
        for state in [*orchard.nodes.values(), *saved_states]:
            for actor, n in state.clock.items():
                require(n <= orchard.nodes[actor].clock.get(actor, 0), "replica counter behind known history")
            for key, a, n in dot_rows(state):
                require(owners.setdefault((a, n), key) == key, "dot assigned to different keys")
        return orchard

    def replica(self, actor, active=True):
        require(actor in self.nodes, f"unknown replica {actor!r}")
        require(not active or actor not in self.parked, f"replica {actor!r} is parked")
        return self.nodes[actor]

    def step(self, words):
        event = self.apply(words, explain=True)
        if "state" in event:
            event["state"] = event["state"].pack()
        return event

    def apply(self, words, explain=False):
        op, *args = words
        for arg in args:
            name(arg)
        if op == "replicas":
            require(not self.nodes, "replicas already initialized")
            require(args and len(args) == len(set(args)), "supply distinct replica names")
            self.nodes = {a: State() for a in args}
            return {"members": sorted(args)}
        require(self.nodes, "initialize with replicas")
        arity = {"add": 2, "remove": 2, "send": 2, "deliver": 2, "checkpoint": 1, "restore": 1,
                 "converged": 0}
        if op == "expect":
            require(args, "expect needs a replica and optional keys")
            state = self.replica(args[0], active=False)
            require(sorted(args[1:]) == sorted(state.live), f"expect failed, visible keys {sorted(state.live)}")
            return {"replica": args[0], "state": state}
        require(op in arity, f"unknown command {op!r}")
        require(len(args) == arity[op], f"{op} takes {arity[op]} argument(s)")
        if op == "converged":
            first = next(iter(self.nodes.values()))
            require(all(s == first for s in self.nodes.values()), "converged failed: states differ")
            return {"members": sorted(self.nodes), "state": first}
        if op == "deliver":
            label, actor = args
            require(label in self.messages, f"unknown message {label!r}")
            before = self.replica(actor)
            sent = self.messages[label]
            result = before.join(sent)
            self.nodes[actor] = result
            if not explain:
                return
            old_dots, new_dots = dot_rows(before), dot_rows(result)
            changes = {"learned": sorted(new_dots - old_dots), "retired": sorted(old_dots - new_dots),
                       "stale": sorted(dot_rows(sent) - new_dots)}
            return {"replica": actor, "state": result, **changes}
        actor = args[0]
        state = self.replica(actor, active=op != "restore")
        if op == "send":
            label = args[1]
            require(label not in self.messages, f"message {label!r} already exists")
            self.messages[label] = state
        elif op == "checkpoint":
            self.parked.add(actor)
        elif op == "restore":
            require(actor in self.parked, f"replica {actor!r} is already online")
            self.parked.remove(actor)
        elif op == "add":
            self.nodes[actor] = state.add(actor, args[1])
        elif op == "remove":
            self.nodes[actor] = state.remove(args[1])
        return {"replica": actor, "parked": actor in self.parked, "state": self.nodes[actor]}


def events(lines, orchard, *, explain):
    for line_no, text in enumerate(lines, 1):
        try:
            words = shlex.split(text, comments=True)
            if words:
                if explain:
                    yield {"line": line_no, "command": words, **orchard.step(words)}
                else:
                    orchard.apply(words)
                    yield None
        except ValueError as error:
            raise ValueError(f"line {line_no}: {error}") from error
    require(orchard.nodes, "empty scenario")


def replay(lines, orchard):
    return list(events(lines, orchard, explain=True))


def load_store(path):
    def unique(items):
        result = dict(items)
        require(len(items) == len(result), "duplicate JSON field")
        return result
    return Orchard.unpack(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique))


@contextmanager
def writer_lock(path):
    # Hold a stable directory inode across atomic file replacements.
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def save(path, data):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as f:
            tmp = Path(f.name)
            json.dump(data, f, ensure_ascii=False, sort_keys=True, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def readable(trace):
    for e in trace:
        print(f"{e['line']:>3}  {shlex.join(e['command'])}")
        if "state" in e:
            state = e["state"]
            print("     live", json.dumps(state["live"], ensure_ascii=False),
                  " clock", json.dumps(state["clock"], ensure_ascii=False))
        for reason in ("learned", "retired", "stale"):
            if e.get(reason):
                print("    ", reason, json.dumps(e[reason], ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="action")
    run = sub.add_parser("run", help="execute a scenario and print its causal trace")
    run.add_argument("scenario", type=Path)
    run.add_argument("--store", type=Path, help="create or continue a persistent session")
    output = run.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="machine-readable trace and final state")
    output.add_argument("--summary", action="store_true", help="print counts and omit per-step trace")
    show = sub.add_parser("show", help="validate and print a saved session")
    show.add_argument("store", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "show":
            print(json.dumps(load_store(args.store).pack(), ensure_ascii=False, sort_keys=True, indent=2))
            return 0
        store = args.store.resolve() if args.store else None
        scenario = args.scenario
        if store is not None:
            require(store != scenario.resolve() and not (store.exists() and store.samefile(scenario)),
                    "store and scenario must be separate")
        with writer_lock(store) if store else nullcontext():
            world = load_store(store) if store and store.exists() else Orchard()
            with scenario.open(encoding="utf-8") as lines:
                if args.summary:
                    count = sum(1 for _ in events(lines, world, explain=False))
                else:
                    trace = replay(lines, world)
            if store or args.summary:
                archive = world.checkpoint()
            if store:
                save(store, archive)
        if args.summary:
            print(json.dumps({"commands": count, "replicas": len(world.nodes),
                              "messages": len(world.messages), "snapshots": len(archive["snapshots"])}))
        elif args.json:
            print(json.dumps({"trace": trace, "state": world.pack()}, ensure_ascii=False, sort_keys=True))
        else:
            readable(trace)
        return 0
    except (OSError, ValueError, RecursionError) as error:
        print(f"dot-orchard: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
