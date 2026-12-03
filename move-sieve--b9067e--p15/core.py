"""Deterministic stabilizer chain. Arrays map origin to destination."""
from collections import deque

MAX_NODES = 24000
MAX_BUDGET = 2000000


class Invalid(ValueError):
    pass


class Limit(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


class Budget:
    def __init__(self, limit):
        require(type(limit) is int and 1 <= limit <= MAX_BUDGET, "budget outside 1..2000000")
        self.left = limit

    def tick(self, amount=1):
        self.left -= amount
        if self.left < 0:
            raise Limit("operation budget exhausted")


def then(a, b):
    return tuple(b[x] for x in a)


def inverse(p):
    result = list(range(len(p)))
    for i, value in enumerate(p):
        result[value] = i
    return tuple(result)


def instance(raw):
    require(type(raw) is dict and set(raw) == {"points", "moves", "target"}, "expected points, moves, target")
    points = raw["points"]
    def label(value):
        return type(value) is str and 1 <= len(value) <= 64 and value.isprintable()
    require(type(points) is list and 1 <= len(points) <= 32 and all(map(label, points)), "expected 1..32 printable point names")
    require(len(set(points)) == len(points), "duplicate point")
    index = {point: i for i, point in enumerate(points)}
    def mapping(values):
        require(type(values) is list and len(values) == len(points) and all(map(label, values))
                and set(values) == set(points), "image list must contain every point exactly once")
        return tuple(index[x] for x in values)
    moves = raw["moves"]
    require(type(moves) is dict and len(moves) <= 32 and all(map(label, moves)), "expected 0..32 named moves")
    return points, {name: mapping(values) for name, values in moves.items()}, mapping(raw["target"])


class Words:
    """Hash-cons immutable word nodes. Node zero is the empty program."""
    def __init__(self):
        self.nodes = []
        self.ids = {}
        self.add(("id",))

    def add(self, key):
        if key not in self.ids:
            if len(self.nodes) >= MAX_NODES:
                raise Limit("word DAG exceeds 24000 nodes")
            self.ids[key] = len(self.nodes)
            self.nodes.append(list(key))
        return self.ids[key]

    def reverse(self, word):
        if word == 0:
            return 0
        node = self.nodes[word]
        if node[0] == "inv":
            return node[1]
        return self.add(("inv", word))

    def join(self, a, b):
        if not a or not b:
            return a or b
        return self.add(("then", a, b))


def construct(points, moves, budget):
    ident = tuple(range(len(points)))
    words = Words()
    gens = {}
    for name, p in moves.items():
        if p != ident and p not in gens:
            gens[p] = words.add(("move", name))
    levels = []
    for base in ident:
        orbit = {base: (ident, 0)}
        queue = deque([base])
        while queue:
            x = queue.popleft()
            rep, rep_word = orbit[x]
            for g, g_word in gens.items():
                budget.tick()
                y = g[x]
                if y not in orbit:
                    orbit[y] = then(rep, g), words.join(rep_word, g_word)
                    queue.append(y)
        next_gens = {}
        inverses = {x: inverse(rep) for x, (rep, _) in orbit.items()}
        for x, (rep, rep_word) in orbit.items():
            for g, g_word in gens.items():
                budget.tick()
                y = g[x]
                residue = then(then(rep, g), inverses[y])
                if residue != ident and residue not in next_gens:
                    next_gens[residue] = words.join(words.join(rep_word, g_word), words.reverse(orbit[y][1]))
        levels.append({"gens": list(gens.values()),
                       "reps": [orbit[x][1] if x in orbit else None for x in ident]})
        gens = next_gens
    require(not gens, "terminal stabilizer is nontrivial")
    return {"format": "move-sieve/1", "words": words.nodes, "levels": levels}
