"""Search for a shortest trace reaching a specified FIFO depth."""
import argparse
from collections import deque
import json
import sys

from chorus import ProjectionError, project, read_file, replay


def channel(actor, state):
    return (actor, state["peer"]) if state["kind"] == "send" else (state["peer"], actor)


def successors(machines, roles, channel_ids, config, capacity):
    positions, queues = config
    for i, actor in enumerate(roles):
        state = machines[actor]["states"][positions[i]]
        if state["kind"] == "end":
            continue
        sending = state["kind"] == "send"
        slot = channel_ids[channel(actor, state)]
        current = queues[slot]
        if sending:
            if len(current) == capacity:
                continue
            labels = state["on"]
        else:
            if not current or current[0] not in state["on"]:
                continue
            labels = [current[0]]
        for label in labels:
            next_positions = positions[:i] + (state["on"][label],) + positions[i + 1:]
            new_queue = current + (label,) if sending else current[1:]
            next_queues = queues[:slot] + (new_queue,) + queues[slot + 1:]
            event = f"{actor} {'!' if sending else '?'} {state['peer']} {label}"
            yield event, (next_positions, next_queues)


def search(machines, sender, receiver, depth, capacity, budget):
    if sender not in machines or receiver not in machines or sender == receiver:
        raise ProjectionError("the queried channel requires two distinct declared participants")
    if depth < 0 or capacity < 1 or depth > capacity:
        raise ProjectionError("require 0 <= depth <= capacity and capacity >= 1")
    if budget < 1:
        raise ProjectionError("--max-configs must be at least one")
    target = (sender, receiver)
    pairs = {target}
    for role, machine in machines.items():
        for state in machine["states"]:
            if state["kind"] != "end":
                pairs.add(channel(role, state))
    channel_ids = {pair: i for i, pair in enumerate(sorted(pairs))}
    roles = tuple(machines)
    initial = (tuple(machines[r]["start"] for r in roles), ((),) * len(pairs))
    parents = {initial: None}
    pending = deque([initial])
    explored = 0
    info = {"channel": f"{sender}->{receiver}", "depth": depth, "capacity_per_channel": capacity,
            "max_configs": budget}

    def result(status):
        return {**info, "status": status, "explored": explored, "discovered": len(parents)}

    def witness(last):
        path = []
        while parents[last] is not None:
            last, event = parents[last]
            path.append(event)
        path.reverse()
        # Check every returned event against the ordinary unbounded replay engine.
        snapshot = replay(machines, "\n".join(path), prefix=True)
        if len(snapshot["queues"].get(info["channel"], [])) != depth:
            raise RuntimeError("replay disagreed with the reached mailbox depth")
        return {**result("found"), "length": len(path), "trace": path,
                "queues": snapshot["queues"], "cursors": snapshot["cursors"]}

    if depth == 0:
        return witness(initial)
    slot = channel_ids[target]
    while pending:
        state = pending.popleft()
        explored += 1
        for event, following in successors(machines, roles, channel_ids, state, capacity):
            if following in parents:
                continue
            if len(parents) == budget:
                return result("budget_exhausted")
            parents[following] = (state, event)
            if len(following[1][slot]) == depth:
                return witness(following)
            pending.append(following)
    return result("unreachable_within_capacity")


def main():
    cli = argparse.ArgumentParser(description="Find a shortest asynchronous run reaching a channel depth.")
    cli.add_argument("protocol", help="protocol path or - for stdin")
    cli.add_argument("sender")
    cli.add_argument("receiver")
    cli.add_argument("depth", type=int)
    cli.add_argument("--capacity", type=int, default=2, help="capacity of each directed channel")
    cli.add_argument("--max-configs", type=int, default=100000, help="maximum number of distinct configurations")
    cli.add_argument("--max-states", type=int, default=4096, help="local projection state budget per participant")
    cli.add_argument("--format", choices=["json", "trace"], default="json")
    args = cli.parse_args()
    try:
        machines = project(read_file(args.protocol), args.max_states)
        answer = search(machines, args.sender, args.receiver, args.depth, args.capacity, args.max_configs)
    except (OSError, UnicodeError, ProjectionError) as error:
        print(error, file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(answer, indent=2, ensure_ascii=False))
    elif answer["status"] == "found":
        for event in answer["trace"]:
            print(event)
    else:
        print(answer["status"], file=sys.stderr)
    return {"found": 0, "unreachable_within_capacity": 1, "budget_exhausted": 3}[answer["status"]]


if __name__ == "__main__":
    sys.exit(main())
