"""Post hoc checks: orientation on identical unordered shapes and a small-tree oracle."""
import argparse
import csv
import random
import sys
from collections import deque
from functools import cache

from machine import Tree, checked_run, notation, register_needs
from spill import tree_sample


def oriented(tree, variant):
    """Keep every node and operator. Subtraction can acquire a new value."""
    need = register_needs(tree)

    def visit(node):
        if node.op == "CONST":
            return node
        left, right = node.left, node.right
        if (variant == "mirror" or
                variant == "high-left" and need[right] > need[left] or
                variant == "high-right" and need[left] > need[right]):
            left, right = right, left
        return Tree(node.op, left=visit(left), right=visit(right))
    return visit(tree)


def orientation(seed, count, dump):
    rng = random.Random(seed)
    rows = []
    variants = ("original", "mirror", "high-left", "high-right")
    for i in range(count):
        original = tree_sample(rng, 16, "random")
        for variant in variants:
            tree = oriented(original, variant)
            left = checked_run(tree, 2, "ltr")[1]
            su = checked_run(tree, 2, "su")[1]
            rows.append(dict(seed=seed, case=i, variant=variant, expression=notation(tree),
                             value=su["value"], ltr=left["accesses"], su=su["accesses"]))
    if dump:
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
        return
    print(f"Post hoc orientation control | seed {seed} | {count} ordered trees | 16 leaves | K=2")
    print("orientation     LTR     SU     saved    win tie loss")
    for variant in variants:
        group = [row for row in rows if row["variant"] == variant]
        ltr = sum(row["ltr"] for row in group)
        su = sum(row["su"] for row in group)
        diff = [row["ltr"] - row["su"] for row in group]
        win, tie = sum(x > 0 for x in diff), diff.count(0)
        saving = f"{1-su/ltr:.2%}" if ltr else "n/a"
        print(f"{variant:11} {ltr:7} {su:6} {saving:>9} {win:6} {tie:3} {len(group)-win-tie:4}")


@cache
def shapes(leaves):
    if leaves == 1:
        return (None,)
    return tuple((a, b) for n in range(1, leaves)
                 for a in shapes(n) for b in shapes(leaves - n))


def as_tree(shape, values):
    if shape is None:
        return Tree("CONST", next(values))
    return Tree("SUB", left=as_tree(shape[0], values), right=as_tree(shape[1], values))


def lower_bound(tree, budget):
    """0-1 shortest path over all legal orders with arbitrary addressed spill slots."""
    prerequisites = []

    def number(node):
        children = 0 if node.op == "CONST" else number(node.left) | number(node.right)
        bit = 1 << len(prerequisites)
        prerequisites.append((bit, children))
        return bit

    root = number(tree)
    start = (0, 0, 0)  # all nodes computed so far, live in registers, live in memory
    work = deque([(0, start)])
    best = {start: 0}
    while work:
        cost, state = work.popleft()
        if cost != best[state]:
            continue
        done, regs, memory = state
        if regs == root:
            return cost
        room = regs.bit_count() < budget
        edges = []
        for node, children in prerequisites:
            if done & node:
                continue
            if children:
                if regs & children != children:
                    continue
            elif not room:
                continue
            edges.append((0, (done | node, (regs & ~children) | node, memory)))
        for node, _ in prerequisites:
            if regs & node:
                edges.append((1, (done, regs ^ node, memory | node)))
            elif room and memory & node:
                edges.append((1, (done, regs | node, memory ^ node)))
        for weight, next_state in edges:
            distance = cost + weight
            if distance < best.get(next_state, float("inf")):
                best[next_state] = distance
                if weight:
                    work.append((distance, next_state))
                else:
                    work.appendleft((distance, next_state))
    raise RuntimeError("root unreachable")


def exact(limit):
    print("Small-tree oracle | arbitrary child interleaving, random-access spill memory")
    print("leaves shapes budgets   checks differences")
    total = failures = 0
    for n in range(1, limit + 1):
        matches = misses = 0
        for shape in shapes(n):
            tree = as_tree(shape, iter(range(1, n + 1)))
            for budget in (2, 3, 4):
                exact_cost = lower_bound(tree, budget)
                actual = checked_run(tree, budget, "su")[1]["accesses"]
                if exact_cost == actual:
                    matches += 1
                else:
                    misses += 1
                    print(f"mismatch {notation(tree)} K={budget} lower={exact_cost} emitted={actual}")
        total += matches + misses
        failures += misses
        print(f"{n:6} {len(shapes(n)):6} {3:7} {matches+misses:8} {misses:11}")
    print(f"total={total} differences={failures}")
    return int(bool(failures))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="mode", required=True)
    o = commands.add_parser("orientation")
    o.add_argument("--seed", type=int, default=4107)
    o.add_argument("--count", type=int, default=100)
    o.add_argument("--csv", action="store_true")
    e = commands.add_parser("oracle")
    e.add_argument("--max-leaves", type=int, choices=range(1, 8), default=6)
    args = cli.parse_args()
    if args.mode == "orientation":
        if not 1 <= args.count <= 2000:
            cli.error("count must be in 1..2000")
        orientation(args.seed, args.count, args.csv)
    else:
        sys.exit(exact(args.max_leaves))
