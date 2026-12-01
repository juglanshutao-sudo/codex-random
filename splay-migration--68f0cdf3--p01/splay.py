"""Bottom-up splaying on integer keys, with an identical fixed-tree control."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import sys


class Tree:
    def __init__(self, size):
        if type(size) is not int or size < 1:
            raise ValueError("size 必须是正整数")
        self.left = [-1] * size
        self.right = [-1] * size
        self.parent = [-1] * size

        def build(lo, hi, p):
            if lo == hi:
                return -1
            mid = (lo + hi) // 2
            self.parent[mid] = p
            self.left[mid] = build(lo, mid, mid)
            self.right[mid] = build(mid + 1, hi, mid)
            return mid

        self.root = build(0, size, -1)

    def search_cost(self, key):
        node = self.root
        comparisons = 0
        while node != -1:
            comparisons += 1
            if node == key:
                return comparisons
            node = self.left[node] if key < node else self.right[node]
        raise ValueError(f"树中无键 {key}")

    def rotate(self, x):
        p = self.parent[x]
        g = self.parent[p]
        if x == self.left[p]:
            middle = self.right[x]
            self.left[p] = middle
            self.right[x] = p
        else:
            middle = self.left[x]
            self.right[p] = middle
            self.left[x] = p
        if middle != -1:
            self.parent[middle] = p
        self.parent[p] = x
        self.parent[x] = g
        if g == -1:
            self.root = x
        elif self.left[g] == p:
            self.left[g] = x
        else:
            self.right[g] = x

    def promote(self, key):
        rotations = 0
        while self.parent[key] != -1:
            p = self.parent[key]
            g = self.parent[p]
            if g != -1:
                aligned = (self.left[g] == p) == (self.left[p] == key)
                self.rotate(p if aligned else key)
                rotations += 1
            self.rotate(key)
            rotations += 1
        return rotations

    def check(self):
        size = len(self.parent)
        seen = set()
        stack = [(self.root, -1, -1, size)]
        while stack:
            node, parent, lo, hi = stack.pop()
            if not (lo < node < hi and node not in seen and self.parent[node] == parent):
                raise AssertionError("违反 BST 范围、可达性或父指针约束")
            seen.add(node)
            if self.left[node] != -1:
                stack.append((self.left[node], node, lo, node))
            if self.right[node] != -1:
                stack.append((self.right[node], node, node, hi))
        if len(seen) != size:
            raise AssertionError("树中缺少节点")


@dataclass
class Counts:
    fixed: int = 0
    comparisons: int = 0
    rotations: int = 0

    def report(self, price):
        cost = self.comparisons + price * self.rotations
        return dict(fixed=self.fixed, comparisons=self.comparisons,
                    rotations=self.rotations, splay_cost=str(cost),
                    splay_minus_fixed=str(cost - self.fixed))


def replay(size, trace, *, audit=False, details=False, through=None):
    fixed = Tree(size)
    moving = Tree(size)
    counts = Counts()
    steps = []
    for index, key in enumerate(trace):
        if type(key) is not int or not 0 <= key < size:
            raise ValueError(f"第 {index + 1} 个键必须是 0..{size - 1} 范围内的整数")
        if through is not None and index >= through:
            continue
        root_before = moving.root
        static = fixed.search_cost(key)
        comparisons = moving.search_cost(key)
        rotations = moving.promote(key)
        if audit:
            moving.check()
            if moving.root != key or rotations != comparisons - 1:
                raise AssertionError("访问后根或单步旋转数不符")
        counts.fixed += static
        counts.comparisons += comparisons
        counts.rotations += rotations
        if details:
            steps.append(dict(step=index + 1, key=key, root_before=root_before,
                              root_after=moving.root, fixed=static,
                              comparisons=comparisons, rotations=rotations))
    return counts, moving, steps


def main():
    parser = argparse.ArgumentParser(description="重播同一查询轨迹，比较伸展树与固定平衡树")
    parser.add_argument("input", help='JSON 文件，含 size 和 trace 数组')
    parser.add_argument("--through", type=int, help="只执行前 k 步（含 k，可为零）")
    parser.add_argument("--rotation-price", default="1", help="旋转相对价格，如 0、1/2、1")
    parser.add_argument("--steps", action="store_true", help="输出每步计数和最终树的左右孩子")
    parser.add_argument("--audit", action="store_true", help="每步检查树不变量")
    args = parser.parse_args()
    try:
        doc = json.loads(Path(args.input).read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or "size" not in doc or not isinstance(doc.get("trace"), list):
            raise ValueError("需要包含 size 和 trace 数组的对象")
        trace = doc["trace"]
        count = len(trace) if args.through is None else args.through
        if not 0 <= count <= len(trace):
            raise ValueError("--through 超出输入轨迹长度")
        price = Fraction(args.rotation_price)
        if price < 0:
            raise ValueError("旋转价格须非负")
        costs, tree, steps = replay(doc["size"], trace, audit=args.audit, details=args.steps, through=count)
        result = dict(accesses=count, root=tree.root, rotation_price=str(price), **costs.report(price))
        if args.steps:
            result.update(steps=steps, left=tree.left, right=tree.right)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, ZeroDivisionError) as error:
        parser.exit(2, f"输入错误：{error}\n")


if __name__ == "__main__":
    main()
