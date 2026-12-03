"""Endpoint projection for labelled, guarded multiparty protocols."""


import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys


class ProjectionError(ValueError):
    pass


def action_shape(actions):
    """Determine the one locally selectable operation at an observation frontier."""
    first_kind, first_peer, first_labels = actions[0]
    for kind, peer, labels in actions[1:]:
        if kind != first_kind:
            raise ProjectionError(f"conflicting actions {first_kind} and {kind}")
        if peer != first_peer:
            raise ProjectionError(f"different peers {first_peer} and {peer}")
        if kind == "send" and labels != first_labels:
            raise ProjectionError(f"uninformed output labels {sorted(first_labels)} vs {sorted(labels)}")
    return first_kind, first_peer


ID = r"[A-Za-z_][A-Za-z0-9_]*"
END = "end"


@dataclass
class Node:
    line: int
    sender: str
    receiver: str
    branches: dict

    def visible(self, role):
        return role in (self.sender, self.receiver)


def clean_lines(text):
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.partition("#")[0].strip()
        if line:
            yield number, line


def parse(text):
    nodes = {}
    roles = []
    start = None
    start_line = 0
    for number, line in clean_lines(text):
        def fail(message):
            raise ProjectionError(f"line {number}: {message}")

        fields = line.split()
        match = re.fullmatch(rf"({ID})\s*:\s*(.*)", line)
        if not match and fields[0] == "roles":
            if roles or len(fields) < 3 or any(not re.fullmatch(ID, r) for r in fields[1:]):
                fail("expected one roles declaration with at least two identifiers")
            roles = fields[1:]
            if len(set(roles)) != len(roles):
                fail("duplicate role")
            continue
        if not match and fields[0] == "start":
            if start is not None or len(fields) != 2 or not re.fullmatch(ID, fields[1]):
                fail("expected one start declaration with one state")
            start, start_line = fields[1], number
            continue
        if not match:
            fail("expected STATE: Sender -> Receiver { label: next, ... } or STATE: goto target")
        name, body = match.groups()
        if name == END or name in nodes:
            fail(f"duplicate or reserved state {name}")
        jump = re.fullmatch(rf"goto\s+({ID})", body)
        if jump:
            nodes[name] = Node(number, "", "", {"": jump[1]})
            continue
        step = re.fullmatch(rf"({ID})\s*->\s*({ID})\s*\{{(.*)\}}", body)
        if not step:
            fail("invalid interaction")
        sender, receiver, edges = step.groups()
        if sender == receiver:
            fail("self communication")
        branches = {}
        for edge in edges.split(","):
            branch = re.fullmatch(rf"\s*({ID})\s*:\s*({ID})\s*", edge)
            if not branch:
                fail("expected label: next for every branch")
            label, target = branch.groups()
            if label in branches:
                fail(f"duplicate label {label}")
            branches[label] = target
        nodes[name] = Node(number, sender, receiver, branches)
    if not roles or start is None:
        raise ProjectionError("missing roles or start declaration")
    if start != END and start not in nodes:
        raise ProjectionError(f"line {start_line}: undeclared start state {start}")
    for node in nodes.values():
        if node.sender and (node.sender not in roles or node.receiver not in roles):
            raise ProjectionError(f"line {node.line}: undeclared participant {node.sender} -> {node.receiver}")
        for target in node.branches.values():
            if target != END and target not in nodes:
                raise ProjectionError(f"line {node.line}: undeclared state {target}")

    reachable = set()
    stack = [start]
    while stack:
        state = stack.pop()
        if state == END or state in reachable:
            continue
        reachable.add(state)
        stack.extend(nodes[state].branches.values())
    for name, node in nodes.items():
        if name not in reachable:
            raise ProjectionError(f"line {node.line}: unreachable state {name}")

    checked = set()
    for name in nodes:
        chain = set()
        while name != END and not nodes[name].sender and name not in checked:
            if name in chain:
                raise ProjectionError(f"line {nodes[name].line}: unguarded goto cycle at {name}")
            chain.add(name)
            name = nodes[name].branches[""]
        checked.update(chain)
    return roles, start, nodes


def frontier(seed, role, nodes):
    """Follow invisible transitions; a silent infinite run has no next local action."""
    visible = set()
    finished = set()
    active = {}
    path = []
    terminal = {}
    stack = [(seed, False)]
    while stack:
        name, leaving = stack.pop()
        if leaving:
            del active[name]
            path.pop()
            finished.add(name)
        elif name == END:
            visible.add(END)
            terminal.setdefault("end", tuple(path[-1:]))
        elif nodes[name].visible(role):
            visible.add(name)
        elif name in active:
            visible.add(END)
            if "cycle" not in terminal:
                terminal["cycle"] = tuple(path[active[name]:]) + (name,)
        elif name not in finished:
            active[name] = len(path)
            path.append(name)
            stack.append((name, True))
            stack.extend((target, False) for target in nodes[name].branches.values())
    return frozenset(visible), terminal


def machine(role, start, nodes, limit):
    closures = {}

    def close(seed):
        if seed not in closures:
            closures[seed] = frontier(seed, role, nodes)
        return closures[seed]

    initial, initial_terminal = close(start)
    witnesses = {initial: initial_terminal}
    pending = deque([initial])
    ids = {initial: 0}
    states = []
    while pending:
        sources = pending.popleft()
        actions = []
        continuations = defaultdict(set)
        terminal_sources = defaultdict(dict)
        origin = []
        for name in sorted(sources):
            if name == END:
                actions.append(("end", "", set()))
                origin.append({"state": END})
                continue
            node = nodes[name]
            kind, peer = ("send", node.receiver) if role == node.sender else ("receive", node.sender)
            actions.append((kind, peer, set(node.branches)))
            origin.append({"state": name, "line": node.line})
            for label, target in node.branches.items():
                next_nodes, terminal = close(target)
                continuations[label].update(next_nodes)
                for cause, path in terminal.items():
                    terminal_sources[label].setdefault(cause, path or (name,))
        try:
            kind, peer = action_shape(actions)
        except ProjectionError as error:
            def location(name):
                return f"{name} (line {nodes[name].line})"

            locations = [location(o["state"]) for o in origin if "line" in o]
            for cause, path in witnesses.get(sources, {}).items():
                if cause == "cycle":
                    locations.append("silent cycle " + " -> ".join(map(location, path)))
                else:
                    locations.append("explicit end" + (" from " + location(path[0]) if path else ""))
            raise ProjectionError(f"role {role}, states {', '.join(locations)}: {error}") from None
        transitions = {}
        for label in sorted(continuations):
            after = frozenset(continuations[label])
            if after not in ids:
                if len(ids) >= limit:
                    raise ProjectionError(f"role {role}: state limit {limit} reached; increase --max-states")
                ids[after] = len(ids)
                pending.append(after)
                witnesses[after] = terminal_sources[label]
            transitions[label] = ids[after]
        states.append({"kind": kind, "peer": peer or None, "on": transitions, "origin": origin})
    return {"start": 0, "states": states}


def project(source, limit=4096):
    roles, start, nodes = parse(source)
    if limit < 1:
        raise ProjectionError("--max-states must be positive")
    return {role: machine(role, start, nodes, limit) for role in roles}


def replay(machines, trace, prefix=False):
    cursors = {role: machine["start"] for role, machine in machines.items()}
    queues = defaultdict(deque)
    journal = []
    for line, event in clean_lines(trace):
        match = re.fullmatch(rf"({ID})\s+([!?])\s+({ID})\s+({ID})", event)
        if not match:
            raise ProjectionError(f"trace line {line}: expected ROLE ! PEER label or ROLE ? PEER label")
        actor, op, peer, label = match.groups()
        if actor not in machines or peer not in machines:
            raise ProjectionError(f"trace line {line}: undeclared participant in {event}")
        old = cursors[actor]
        local = machines[actor]["states"][old]
        kind = "send" if op == "!" else "receive"
        if kind != local["kind"] or peer != local["peer"] or label not in local["on"]:
            raise ProjectionError(f"trace line {line}: {event}, {actor}@{old} expects {local['kind']} "
                                  f"{local['peer']} {sorted(local['on'])}")
        channel = (actor, peer) if op == "!" else (peer, actor)
        queue = queues[channel]
        if op == "!":
            queue.append(label)
        else:
            if not queue or queue[0] != label:
                head = queue[0] if queue else "<empty>"
                raise ProjectionError(f"trace line {line}: {event}, FIFO head {channel[0]}->{channel[1]} is {head}")
            queue.popleft()
        cursors[actor] = local["on"][label]
        journal.append({"line": line, "event": event, "from": old, "to": cursors[actor], "channel_depth": len(queue)})
    remaining = {f"{a}->{b}": list(q) for (a, b), q in sorted(queues.items()) if q}
    active = [r for r, pos in cursors.items() if machines[r]["states"][pos]["kind"] != "end"]
    complete = not active and not remaining
    if not complete and not prefix:
        raise ProjectionError(f"trace incomplete: active roles {active}, queued {remaining}; use --prefix for a snapshot")
    return {"status": "complete" if complete else "prefix", "steps": journal, "cursors": cursors, "queues": remaining}


def read_file(path):
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def main():
    cli = argparse.ArgumentParser(description="Project labelled multiparty protocols and replay FIFO traces.")
    commands = cli.add_subparsers(dest="command", required=True)
    for command in ("project", "replay"):
        parser = commands.add_parser(command)
        parser.add_argument("protocol", help="protocol path, or - for stdin")
        parser.add_argument("--max-states", type=int, default=4096, help="local state budget per participant")
        if command == "replay":
            parser.add_argument("trace", help="trace path, or - for stdin")
            parser.add_argument("--prefix", action="store_true", help="return cursors and queued messages for an unfinished trace")
    args = cli.parse_args()
    try:
        if args.command == "replay" and args.protocol == args.trace == "-":
            raise ProjectionError("protocol and trace cannot both use stdin")
        machines = project(read_file(args.protocol), args.max_states)
        out = {"machines": machines} if args.command == "project" else replay(machines, read_file(args.trace), args.prefix)
        print(json.dumps(out, ensure_ascii=False, indent=2))
    except (ProjectionError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
