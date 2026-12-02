"""Finite absorbing multigraphs, exact Dirichlet solver, and two walks."""
from dataclasses import dataclass
from fractions import Fraction
from random import Random

SINKS = {"L", "R"}


@dataclass
class Graph:
    name: str
    source: str
    edges: dict[str, tuple[str, ...]]

    def validate(self):
        if self.source not in self.edges or SINKS.intersection(self.edges):
            raise ValueError("source must be transient and sinks have no outgoing edges")
        known = self.edges.keys() | SINKS
        if any(not row or set(row) - known for row in self.edges.values()):
            raise ValueError("empty edge list or unknown destination")
        reaching = set(SINKS)
        while True:
            expanded = reaching | {v for v, row in self.edges.items() if reaching.intersection(row)}
            if reaching == expanded:
                break
            reaching = expanded
        if not reaching.issuperset(self.edges):
            raise ValueError("at least one transient vertex cannot reach either sink")


def rectangle(name, height, width, start):
    def vertex(point):
        if point == (0, 0):
            return "L"
        if point == (height - 1, width - 1):
            return "R"
        return f"{point[0]},{point[1]}"

    edges = {}
    for r in range(height):
        for c in range(width):
            v = vertex((r, c))
            if v in SINKS:
                continue
            neighbors = ((r-1, c), (r, c-1), (r, c+1), (r+1, c))
            edges[v] = tuple(vertex((i, j)) for i, j in neighbors if 0 <= i < height and 0 <= j < width)
    return Graph(name, vertex(start), edges)


def fixtures():
    graphs = [
        rectangle("path", 1, 10, (0, 4)),
        rectangle("ladder", 2, 5, (1, 0)),
        rectangle("grid", 5, 5, (1, 2)),
        Graph("clustered", "S", {"S": tuple("L" * 32 + "R" * 32)}),
        Graph("alternating", "S", {"S": tuple("LR" * 32)}),
        Graph("gate", "S", {"S": ("G", "L"), "G": ("G",) * 63 + ("R",)}),
    ]
    return {g.name: g for g in graphs}


def harmonic(graph):
    """Integer degree equations, with exact Gauss-Jordan elimination."""
    graph.validate()
    nodes = list(graph.edges)
    index = {v: i for i, v in enumerate(nodes)}
    matrix = []
    for v, successors in graph.edges.items():
        row = [Fraction(0) for _ in range(len(nodes) + 1)]
        row[index[v]] = Fraction(len(successors))
        for target in successors:
            if target in index:
                row[index[target]] -= 1
            elif target == "R":
                row[-1] += 1
        matrix.append(row)
    for col in range(len(nodes)):
        pivot = next(i for i in range(col, len(nodes)) if matrix[i][col])
        matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
        divisor = matrix[col][col]
        matrix[col] = [n / divisor for n in matrix[col]]
        for i, row in enumerate(matrix):
            if i != col and row[col]:
                factor = row[col]
                matrix[i] = [x - factor * y for x, y in zip(row, matrix[col])]
    solution = {"L": Fraction(0), "R": Fraction(1)}
    solution.update({v: row[-1] for v, row in zip(nodes, matrix)})
    for v, arcs in graph.edges.items():
        if solution[v] * len(arcs) != sum(solution[w] for w in arcs):
            raise ArithmeticError(f"harmonic residual at {v}")
    return solution


class Walk:
    """Cursor denotes the next edge; resetting a chip never resets cursors."""
    def __init__(self, graph, method, key):
        self.graph = graph
        self.method = method
        self.rng = Random(key)
        self.cursor = {v: 0 for v in graph.edges}
        if method == "rotor-phase":
            self.cursor = {v: self.rng.randrange(len(row)) for v, row in graph.edges.items()}
        elif method == "rotor-offset":
            if len(graph.edges) != 1 or not 0 <= key < len(graph.edges[graph.source]):
                raise ValueError("rotor-offset needs one transient vertex and a valid edge index")
            self.cursor[graph.source] = key
        elif method not in {"rotor-zero", "random"}:
            raise ValueError("unknown walk method")
        self.at = graph.source
        self.steps = self.chips = self.right = 0
        self.last_edge = 0

    def step(self):
        v = self.at
        arcs = self.graph.edges[v]
        if self.method == "random":
            i = self.rng.randrange(len(arcs))
        else:
            i = self.cursor[v]
            self.cursor[v] = (i + 1) % len(arcs)
        self.last_edge = i
        dest = arcs[i]
        self.steps += 1
        if dest in SINKS:
            self.chips += 1
            self.right += dest == "R"
            self.at = self.graph.source
        else:
            self.at = dest
        return dest
