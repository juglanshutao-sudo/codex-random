"""Rooted PQ reduction for distinct leaves and a linear frontier."""
from dataclasses import dataclass
from math import factorial, prod


class Impossible(ValueError):
    """No frontier of the current tree accommodates the requested interval."""


@dataclass(frozen=True)
class Node:
    kind: str
    children: tuple
    ids: frozenset

    def frontier(self):
        if self.kind == "L":
            return [next(iter(self.ids))]
        return [x for child in self.children for x in child.frontier()]

    def count(self):
        if self.kind == "L":
            return 1
        ways = factorial(len(self.children)) if self.kind == "P" else 2
        return ways * prod(child.count() for child in self.children)

    def record(self):
        if self.kind == "L":
            return self.frontier()[0]
        return {self.kind: [c.record() for c in self.children]}


def group(kind, children):
    children = tuple(children)
    if len(children) == 1:
        return children[0]
    if not children:
        raise ValueError("节点不能没有子项")
    return Node(kind, children, frozenset().union(*(c.ids for c in children)))


def initial(ids):
    return group("P", [Node("L", (), frozenset([x])) for x in ids])


def mark(node, selected):
    if node.ids.isdisjoint(selected):
        return "E"
    if node.ids <= selected:
        return "F"
    return "M"


def pack(nodes):
    return [group("P", nodes)] if nodes else []


def split_p(children, selected):
    groups = {"E": [], "M": [], "F": []}
    for child in children:
        groups[mark(child, selected)].append(child)
    return groups["E"], groups["M"], groups["F"]


def expose(node, selected):
    """A partial child's ordered pieces when its selected end must face right.

    Each piece is homogeneous. Reversing all pieces moves the selected end
    to the left; subtrees inside individual pieces retain their freedoms.
    """
    if node.kind == "P":
        empty, mixed, full = split_p(node.children, selected)
        if len(mixed) > 1:
            raise Impossible("一个边界分支有两个部分命中的子组，无法把标签推到同一端")
        boundary = expose(mixed[0], selected) if mixed else []
        return pack(empty) + boundary + pack(full)

    for direction in (node.children, node.children[::-1]):
        marks = [mark(c, selected) for c in direction]
        # E* M? F* is the only pattern whose filled end can face right.
        if marks != sorted(marks, key="EMF".index) or marks.count("M") > 1:
            continue
        pieces = []
        for child, state in zip(direction, marks):
            pieces.extend(expose(child, selected) if state == "M" else [child])
        return pieces
    raise Impossible("Q 组的正反向都无法让标签靠到一端")


def reduce_tree(node, selected):
    selected = frozenset(selected)
    if not selected <= node.ids:
        raise ValueError("标签含墙外展品")
    if len(selected) <= 1 or selected == node.ids:
        return node

    # Find the lowest node containing the entire interval. Ancestors retain
    # their original ability to move all outside branches independently.
    for i, child in enumerate(node.children):
        if selected <= child.ids:
            updated = reduce_tree(child, selected)
            return group(node.kind, (*node.children[:i], updated, *node.children[i+1:]))

    if node.kind == "P":
        empty, mixed, full = split_p(node.children, selected)
        if len(mixed) > 2:
            raise Impossible("P 组有三个部分命中的子组，但连续区间只有两端")
        if not mixed:
            return group("P", [*empty, *pack(full)])
        pieces = expose(mixed[0], selected) + pack(full)
        if len(mixed) == 2:
            pieces += expose(mixed[1], selected)[::-1]
        return group("P", [*empty, group("Q", pieces)])

    states = [mark(c, selected) for c in node.children]
    hits = [i for i, state in enumerate(states) if state != "E"]
    left, right = hits[0], hits[-1]
    if any(state != "F" for state in states[left+1:right]):
        raise Impossible("Q 组两端命中之间包含空组或部分命中组")
    pieces = []
    for i, (child, state) in enumerate(zip(node.children, states)):
        if state != "M":
            pieces.append(child)
        else:
            boundary = expose(child, selected)
            pieces.extend(boundary if i == left else boundary[::-1])
    return group("Q", pieces)


def orient(tree, order):
    """Reconstruct an arrangement from a saved concrete frontier."""
    if len(order) != len(tree.ids) or set(order) != tree.ids:
        raise ValueError("保存的展墙与展品 ID 不符")
    position = {x: i for i, x in enumerate(order)}

    def arrange(node):
        if node.kind == "L":
            return node
        children = sorted(node.children, key=lambda c: min(position[x] for x in c.ids))
        if node.kind == "Q" and tuple(children) not in (node.children, node.children[::-1]):
            raise ValueError("保存的展墙违反 Q 组顺序")
        return group(node.kind, [arrange(c) for c in children])

    out = arrange(tree)
    if out.frontier() != list(order):
        raise ValueError("保存的展墙拆散了分组")
    return out


def move(node, path, operation, indices=()):
    if path:
        i = path[0]
        if i < 0 or i >= len(node.children):
            raise ValueError("节点路径不存在")
        child = move(node.children[i], path[1:], operation, indices)
        return group(node.kind, (*node.children[:i], child, *node.children[i+1:]))
    if node.kind != operation:
        raise ValueError("这个节点不能执行该操作")
    if operation == "Q":
        return group("Q", node.children[::-1])
    if sorted(indices) != list(range(len(node.children))):
        raise ValueError("请将全部子项编号各写一次")
    return group("P", [node.children[i] for i in indices])


def numbered_frontier(tree, index):
    """Unrank a frontier using a stable orientation of this tree, without listing permutations."""
    if not 0 <= index < tree.count():
        raise ValueError("序号不在当前合法挂法数范围内")
    if tree.kind == "L":
        return tree.frontier()

    children = list(tree.children)
    if tree.kind == "P":
        children.sort(key=lambda node: min(node.ids))
    elif min(children[-1].ids) < min(children[0].ids):
        children.reverse()
    # A node contributes a child ordering and one independent choice inside every child.
    block = prod(child.count() for child in children)
    order_rank, within = divmod(index, block)
    if tree.kind == "P":
        pool, order = children, []
        while pool:
            position, order_rank = divmod(order_rank, factorial(len(pool)-1))
            order.append(pool.pop(position))
    else:
        order = children if order_rank == 0 else list(reversed(children))
    result = []
    for child in order:
        block //= child.count()
        child_rank, within = divmod(within, block)
        result.extend(numbered_frontier(child, child_rank))
    return result
