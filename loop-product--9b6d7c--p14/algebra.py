"""Temperley–Lieb basis monomials. Internal top and bottom rows run left to right."""
from dataclasses import dataclass
import re

Diagram = tuple[tuple[int, int], ...]


def width(n):
    if type(n) is not int or not 1 <= n <= 64:
        raise ValueError("宽度 n 应为 1–64 的整数")
    return n


def canonical(n, pairs):
    """Validate and normalize using order around the rectangle."""
    if len(pairs) != n:
        raise ValueError(f"应有 {n} 对端点，收到 {len(pairs)} 对")
    pairs = tuple(sorted(tuple(sorted(pair)) for pair in pairs))
    if sorted(v for pair in pairs for v in pair) != list(range(n * 2)):
        raise ValueError("每个端点必须恰好出现一次")
    mates = {v: w for a, b in pairs for v, w in ((a, b), (b, a))}
    stack = []
    seen = set()
    for v in (*range(n), *reversed(range(n, 2 * n))):
        if mates[v] not in seen:
            stack.append(v)
        elif stack.pop() != mates[v]:
            raise ValueError("配对相交，请按 T1…Tn、Bn…B1 的周界顺序检查")
        seen.add(v)
    return pairs


def identity(n):
    return tuple((i, i + n) for i in range(n))


def generator(n, i):
    if not 1 <= i < n:
        raise ValueError(f"生成元 e{i} 越界，要求 1 ≤ i < {n}")
    j = i - 1
    pairs = [(k, k + n) for k in range(n) if k not in (j, j + 1)]
    return canonical(n, pairs + [(j, j + 1), (j + n, j + n + 1)])


def label(n, point, rows="TB"):
    return f"{rows[point // n]}{point % n + 1}"


def named_pairs(n, pairs):
    return [[label(n, a), label(n, b)] for a, b in pairs]


def read_factor(n, factor):
    if isinstance(factor, str):
        match = re.fullmatch(r"e([1-9][0-9]*)", factor)
        if not match:
            raise ValueError(f"无法识别生成元 {factor!r}，示例 e1")
        return generator(n, int(match[1]))
    if not isinstance(factor, list):
        raise ValueError("因子应为生成元字符串或配对列表")
    pairs = []
    for pair in factor:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("每条弧必须恰有两个端点，如 [\"T1\", \"B1\"]")
        endpoints = []
        for token in pair:
            match = isinstance(token, str) and re.fullmatch(r"([TB])([1-9][0-9]*)", token)
            if not match or int(match[2]) > n:
                raise ValueError(f"无效端点 {token!r}，本图使用 T1…T{n} 与 B1…B{n}")
            endpoints.append((match[1] == "B") * n + int(match[2]) - 1)
        pairs.append(endpoints)
    return canonical(n, pairs)


@dataclass(frozen=True)
class Walk:
    vertices: tuple[int, ...]
    edges: tuple[int, ...]

    @property
    def closed(self):
        return self.vertices[0] == self.vertices[-1]


@dataclass(frozen=True)
class Product:
    diagram: Diagram
    walks: tuple[Walk, ...]

    @property
    def exponent(self):
        return sum(walk.closed for walk in self.walks)


def multiply(n, upper, lower):
    """Compose two validated basis diagrams and preserve every edge witness."""
    edges = list(upper) + [(a + n, b + n) for a, b in lower]
    incident = [[] for _ in range(3 * n)]
    for index, (a, b) in enumerate(edges):
        incident[a].append(index)
        incident[b].append(index)

    # Trace boundary-to-boundary paths first. Remaining edges lie on pure cycles.
    visited = set()
    walks = []
    outer_pairs = []
    starts = (*range(n), *range(2 * n, 3 * n), *range(n, 2 * n))
    for start in starts:
        current = start
        vertices = [start]
        traversed = []
        while (index := next((e for e in incident[current] if e not in visited), None)) is not None:
            visited.add(index)
            traversed.append(index)
            a, b = edges[index]
            current = b if current == a else a
            vertices.append(current)
        if not traversed:
            continue
        walk = Walk(tuple(vertices), tuple(traversed))
        walks.append(walk)
        if not walk.closed:
            outer_pairs.append(tuple(v if v < n else v - n for v in (start, current)))
    return Product(canonical(n, outer_pairs), tuple(walks))
