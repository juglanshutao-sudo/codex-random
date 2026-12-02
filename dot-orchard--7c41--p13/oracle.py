"""Check production ORSWOT against an unbounded explicit add / tombstone history."""
import argparse
from dataclasses import dataclass, field
import random

from orchard import State, dot_rows


@dataclass
class History:
    born: frozenset = field(default_factory=frozenset)
    dead: frozenset = field(default_factory=frozenset)

    def edit(self, actor, key, add):
        retired = frozenset(row for row in self.born if row[0] == key)
        births = self.born
        if add:
            issued = sum(writer == actor for _, writer, _ in births)
            births = births | {(key, actor, issued + 1)}
        return History(births, self.dead | retired)

    def union(self, other):
        return History(self.born | other.born, self.dead | other.dead)

    def compare(self, compact):
        assert self.dead <= self.born
        assert self.born - self.dead == dot_rows(compact), (self, compact)
        writers = {}
        for _, actor, n in self.born:
            writers.setdefault(actor, set()).add(n)
        for counters in writers.values():
            assert min(counters) == 1 and max(counters) == len(counters)
        assert compact.clock == {a: len(counters) for a, counters in writers.items()}


def simulate(seed, steps):
    rng = random.Random(seed)
    nodes, histories = [State() for _ in range(3)], [History() for _ in range(3)]
    packets = []
    for i in range(steps):
        who = rng.randrange(3)
        actor = ("west", "east", "hill")[who]
        key = rng.choice(("梨", "plum", "apricot", "fig", "peach"))
        kind = rng.randrange(10)
        if kind < 6:
            add = kind < 3
            nodes[who] = nodes[who].add(actor, key) if add else nodes[who].remove(key)
            histories[who] = histories[who].edit(actor, key, add)
        elif kind == 6 or not packets:
            packets.append((nodes[who], histories[who]))
        else:
            state, hist = rng.choice(packets)
            nodes[who] = nodes[who].join(state)
            histories[who] = histories[who].union(hist)
        try:
            histories[who].compare(nodes[who])
            a, b, c = rng.sample(nodes, 3)
            assert a.join(a) == a
            assert a.join(b) == b.join(a)
            assert a.join(b).join(c) == a.join(b.join(c))
        except AssertionError as error:
            raise AssertionError(f"seed={seed} step={i + 1}") from error
    total = histories[0].union(histories[1]).union(histories[2])
    for who in range(3):
        final = nodes[who]
        for saved in reversed(nodes):
            final = final.join(saved)
        for stale, _ in packets:
            final = final.join(stale)
        total.compare(final)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default=32, type=int)
    parser.add_argument("--steps", default=240, type=int)
    args = parser.parse_args()
    if args.seeds < 1 or args.steps < 1:
        parser.error("seeds and steps must be positive")
    if not __debug__:
        parser.error("run without -O so oracle assertions are active")
    for seed in range(args.seeds):
        simulate(seed, args.steps)
    count = args.seeds * args.steps
    print(f"PASS {args.seeds} seeds × {args.steps} steps = {count} intermediate histories")
    print(f"PASS {count} checks each: idempotence / commutativity / associativity")
    print(f"PASS {3 * args.seeds} final full-state exchanges and replay of all stale messages")
