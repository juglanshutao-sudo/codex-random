"""Enumerate all ordered full binary tree shapes and every sibling-order schedule."""
from functools import cache
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from certificate import verify
from compiler import compile_source


@cache
def trees(n):
    if n == 1:
        return ("x",)
    return tuple((left, right) for k in range(1, n)
                 for left, right in product(trees(k), trees(n-k)))


def source(node):
    if node == "x":
        return node
    return "(" + source(node[0]) + "-" + source(node[1]) + ")"


def schedules(node):
    if node == "x":
        yield (1,)
        return
    for a, b in product(schedules(node[0]), schedules(node[1])):
        yield a + b + (-1,)
        yield b + a + (-1,)


def peak(deltas):
    height, high = 0, 0
    for change in deltas:
        height += change
        high = max(high, height)
    assert height == 1
    return high


if __name__ == "__main__":
    total_shapes = total_orders = 0
    print("leaves  shapes  schedules  shapes_improved  largest_saving")
    for leaves in range(1, 9):
        shapes = orders = improved = best = 0
        for tree in trees(leaves):
            p = compile_source(source(tree))
            verify(p)
            marks = [peak(deltas) for deltas in schedules(tree)]
            row = p["proof"][-1]
            assert marks[0] == row["left"] and min(marks) == row["min"], source(tree)
            saved = marks[0] - min(marks)
            shapes += 1
            orders += len(marks)
            improved += saved > 0
            best = max(best, saved)
        print(f"{leaves:6} {shapes:7} {orders:10} {improved:16} {best:15}")
        total_shapes += shapes
        total_orders += orders
    print(f"verified {total_shapes} shapes, {total_orders} schedules")
