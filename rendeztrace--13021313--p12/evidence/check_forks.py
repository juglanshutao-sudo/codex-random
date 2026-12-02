"""Compare the fork finder with unmerged terminal schedules on finite models."""
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evidence.v0 import schedules
from fork import find_fork
from language import Program, parse
from replay import replay
from search import explore


def check(program):
    # For each prefix state and first move, record every possible terminal
    # outcome by enumerating the entire trace tree without using search().
    futures = defaultdict(lambda: defaultdict(set))
    histories = 0
    for kind, history in schedules(program.code):
        histories += 1
        pc = [0] * len(program.names)
        for sender, receiver, channel in history:
            move = (program.names[sender], program.names[receiver], channel)
            futures[tuple(pc)][move].add(kind)
            pc[sender] += 1
            pc[receiver] += 1
    decisions = []
    choices = 0
    for pc, moves in futures.items():
        choices += len(moves) > 1
        if {"deadlock"} in moves.values() and {"complete"} in moves.values():
            decisions.append(pc)
    report = find_fork(explore(program))
    assert (report["status"] == "found") == bool(decisions)
    if decisions:
        fork = report["fork"]
        state = tuple(fork["pc"])
        assert state in decisions
        assert 2 * len(fork["prefix"]) == min(map(sum, decisions))
        for kind, cert in fork["branches"].items():
            rows = replay(program, cert)
            at = len(fork["prefix"])
            start = rows[at-1][2] if at else (0,) * len(program.names)
            assert state == start
            move = cert["events"][at]
            assert futures[state][move["send"], move["receive"], move["channel"]] == {kind}
    return histories, choices, len(decisions)


def main():
    root = Path(__file__).resolve().parents[1]
    pressroom = parse((root / "examples/pressroom.rv").read_text())
    histories, choices, decisive = check(pressroom)
    print(f"pressroom: {histories} maximal schedules, {choices} states with multiple moves, "
          f"{decisive} states with moves that force opposite outcomes")
    rng = random.Random(1512)
    counts = [0, 0, 0]
    found = 0
    for _ in range(500):
        # A reference schedule guarantees completion; channel reuse may also admit deadlock.
        n = rng.randint(3, 5)
        ops = [[] for _ in range(n)]
        for _ in range(rng.randint(2, 6)):
            sender, receiver = rng.sample(range(n), 2)
            channel = rng.choice("abc")
            ops[sender].append("!" + channel)
            ops[receiver].append("?" + channel)
        program = Program(tuple("ABCDE"[:n]), tuple(tuple(row) for row in ops))
        result = check(program)
        counts = [a+b for a, b in zip(counts, result)]
        found += result[2] > 0
    print(f"seed 1512: 500 programs, {counts[0]} maximal schedules, {found} mixed programs")
    print(f"among generated programs: {counts[1]} states with multiple moves, "
          f"{counts[2]} states with moves that force opposite outcomes")
    print("all fork presence, minimum prefix depths, forced outcomes and replays agreed")


if __name__ == "__main__":
    main()
