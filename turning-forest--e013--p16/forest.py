"""翻径森林。运行 python3 forest.py < samples/three.in。"""
import sys
from dataclasses import dataclass

MOD = 998244353
IDENTITY = (1, 0)


def followed_by(first, second):
    """Apply first, then second."""
    a, b = first
    c, d = second
    return c * a % MOD, (c * b + d) % MOD


@dataclass(slots=True)
class Node:
    value: tuple
    forward: tuple
    backward: tuple
    parent: int = 0
    left: int = 0
    right: int = 0
    flipped: bool = False


class Forest:
    def __init__(self, functions):
        self.nodes = [Node(IDENTITY, IDENTITY, IDENTITY)]  # Empty subtree.
        for a, b in functions:
            value = (a % MOD, b % MOD)
            self.nodes.append(Node(value, value, value))

    def _pull(self, i):
        node = self.nodes[i]
        left, right = self.nodes[node.left], self.nodes[node.right]
        node.forward = followed_by(followed_by(left.forward, node.value), right.forward)
        node.backward = followed_by(followed_by(right.backward, node.value), left.backward)

    def _reverse(self, i):
        if i:
            node = self.nodes[i]
            node.left, node.right = node.right, node.left
            node.forward, node.backward = node.backward, node.forward
            node.flipped = not node.flipped

    def _push(self, i):
        node = self.nodes[i]
        if node.flipped:
            self._reverse(node.left)
            self._reverse(node.right)
            node.flipped = False

    def _is_aux_root(self, i):
        parent = self.nodes[self.nodes[i].parent]
        return parent.left != i and parent.right != i

    def _rotate(self, i):
        node = self.nodes[i]
        p = node.parent
        parent = self.nodes[p]
        g = parent.parent
        if not self._is_aux_root(p):
            grandparent = self.nodes[g]
            if grandparent.left == p:
                grandparent.left = i
            else:
                grandparent.right = i
        node.parent = g
        if parent.right == i:
            middle = node.left
            parent.right, node.left = middle, p
        else:
            middle = node.right
            parent.left, node.right = middle, p
        parent.parent = i
        if middle:
            self.nodes[middle].parent = p
        self._pull(p)
        self._pull(i)

    def _splay(self, i):
        # Push every pending reversal before reading left/right orientation.
        stack = [i]
        while not self._is_aux_root(stack[-1]):
            stack.append(self.nodes[stack[-1]].parent)
        for ancestor in reversed(stack):
            self._push(ancestor)
        while not self._is_aux_root(i):
            p = self.nodes[i].parent
            if not self._is_aux_root(p):
                g = self.nodes[p].parent
                aligned = (self.nodes[p].left == i) == (self.nodes[g].left == p)
                self._rotate(p if aligned else i)
            self._rotate(i)

    def _access(self, i):
        current, previous = i, 0
        while current:
            self._splay(current)
            node = self.nodes[current]
            # The old right child's parent now represents a path-parent edge.
            node.right = previous
            self._pull(current)
            previous, current = current, node.parent
        self._splay(i)

    def _make_root(self, i):
        self._access(i)
        self._reverse(i)

    def _root(self, i):
        self._access(i)
        self._push(i)
        while self.nodes[i].left:
            i = self.nodes[i].left
            self._push(i)
        self._splay(i)
        return i

    def connected(self, u, v):
        return u == v or self._root(u) == self._root(v)

    def link(self, u, v):
        self._make_root(u)
        if self._root(v) == u:
            return False
        self.nodes[u].parent = v
        return True

    def cut(self, u, v):
        self._make_root(u)
        self._access(v)
        if self.nodes[v].left != u:
            return False
        self._push(u)
        if self.nodes[u].right:
            return False
        self.nodes[v].left = 0
        self.nodes[u].parent = 0
        self._pull(v)
        return True

    def update(self, u, a, b):
        self._access(u)
        self.nodes[u].value = a % MOD, b % MOD
        self._pull(u)

    def path(self, u, v):
        self._make_root(u)
        if self._root(v) != u:
            return None
        self._access(v)
        return self.nodes[v].forward


    def trace(self, u, v, x):
        if self.path(u, v) is None:
            return None
        # In-order traversal of the exposed auxiliary tree visits u through v.
        # Pushing pending flags changes representation only, preserving both products.
        stack = []
        current = v
        steps = []
        while current or stack:
            while current:
                self._push(current)
                stack.append(current)
                current = self.nodes[current].left
            current = stack.pop()
            node = self.nodes[current]
            a, b = node.value
            x = (a * x + b) % MOD
            steps.append(f'{current}={x}')
            current = node.right
        return 'TRACE ' + ' '.join(steps)


ARG_COUNTS = {'link': 2, 'cut': 2, 'set': 3, 'connected': 2, 'path': 3, 'trace': 3}


def residue(token):
    """Reduce a signed decimal as it is read, keeping the accumulator bounded."""
    start = int(token.startswith(('+', '-')))
    value = 0
    after_digit = False
    for i in range(start, len(token)):
        char = token[i]
        if char.isdecimal():
            value = (value * 10 + int(char)) % MOD
            after_digit = True
        elif char == '_' and after_digit:
            after_digit = False
        else:
            raise ValueError('系数与实参应为有符号十进制整数')
    if not after_digit:
        raise ValueError('系数与实参应为有符号十进制整数')
    return -value % MOD if token.startswith('-') else value


def execute(forest, words):
    op = words[0]
    if op not in ARG_COUNTS or len(words) - 1 != ARG_COUNTS[op]:
        raise ValueError('未知操作或参数个数不符')
    vertex_end = 2 if op == 'set' else 3
    vertices = list(map(int, words[1:vertex_end]))
    if any(i < 1 or i >= len(forest.nodes) for i in vertices):
        raise ValueError('顶点不在 1..N')
    values = list(map(residue, words[vertex_end:]))
    if op == 'set':
        forest.update(vertices[0], *values)
        return 'OK'
    u, v = vertices
    if op == 'link':
        return 'OK' if forest.link(u, v) else 'CYCLE'
    if op == 'cut':
        return 'OK' if forest.cut(u, v) else 'NO_EDGE'
    if op == 'connected':
        return 'YES' if forest.connected(u, v) else 'NO'
    if op == 'trace':
        return forest.trace(u, v, values[0]) or 'DISCONNECTED'
    affine = forest.path(u, v)
    if affine is None:
        return 'DISCONNECTED'
    a, b = affine
    return f'AFFINE {a} {b} VALUE {(a * values[0] + b) % MOD}'


def run(stream, output):
    rows = ((i, row.split('#', 1)[0].split()) for i, row in enumerate(stream, 1))
    rows = ((i, words) for i, words in rows if words)
    line = 0
    try:
        line, header = next(rows)
        if len(header) != 1 or int(header[0]) < 1:
            raise ValueError('首行应为正顶点数')
        functions = []
        for _ in range(int(header[0])):
            line, pair = next(rows)
            if len(pair) != 2:
                raise ValueError('顶点函数应为两个整数')
            functions.append(tuple(map(residue, pair)))
        forest = Forest(functions)
        for line, words in rows:
            print(execute(forest, words), file=output)
    except StopIteration as exc:
        raise ValueError(f'第 {line} 行后提前结束，缺少初始数据') from exc
    except ValueError as exc:
        raise ValueError(f'第 {line} 行：{exc}') from exc


if __name__ == '__main__':
    try:
        run(sys.stdin, sys.stdout)
    except ValueError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
