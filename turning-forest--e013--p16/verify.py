"""在真实 CLI 上逐行比对由独立邻接表模型判出的答案。"""
import random
import subprocess
import sys
from collections import Counter, deque
from pathlib import Path

ROOT = Path(__file__).parent
MOD = 998244353


def invoke(data):
    return subprocess.run([sys.executable, '-B', str(ROOT / 'forest.py')],
                          input=data, text=True, capture_output=True, check=False)


class Reference:
    def __init__(self, functions):
        self.functions = [None] + functions.copy()
        self.adj = [set() for _ in self.functions]

    def route(self, u, v):
        queue = deque([u])
        parent = {u: 0}
        while queue:
            i = queue.popleft()
            if i == v:
                path = []
                while i:
                    path.append(i)
                    i = parent[i]
                return path[::-1]
            for other in self.adj[i]:
                if other not in parent:
                    parent[other] = i
                    queue.append(other)
        return None

    def evaluate(self, path, x):
        for vertex in path:
            a, b = self.functions[vertex]
            x = (a * x + b) % MOD
        return x

    def step(self, op, u, v, *more):
        if op == 'set':
            self.functions[u] = v, more[0]
            return 'OK'
        if op == 'cut':
            if v not in self.adj[u]:
                return 'NO_EDGE'
            self.adj[u].remove(v)
            self.adj[v].remove(u)
            return 'OK'
        path = self.route(u, v)
        if op == 'link':
            if path:
                return 'CYCLE'
            self.adj[u].add(v)
            self.adj[v].add(u)
            return 'OK'
        if op == 'connected':
            return 'YES' if path else 'NO'
        if path is None:
            return 'DISCONNECTED'
        b = self.evaluate(path, 0)
        a = (self.evaluate(path, 1) - b) % MOD
        return f'AFFINE {a} {b} VALUE {self.evaluate(path, more[0])}'


def fuzz(seed, size, steps):
    rng = random.Random(seed)
    functions = [(rng.randrange(-8, 9), rng.randrange(-50, 51)) for _ in range(size)]
    oracle = Reference(functions)
    lines = [str(size)] + [f'{a} {b}' for a, b in functions]
    expected = []

    def emit(*args):
        expected.append(oracle.step(*args))
        lines.append(' '.join(map(str, args)))

    def pick():
        return rng.randint(1, size)

    def number():
        return rng.choice([0, 1, -1, MOD, MOD - 1, -MOD, rng.randrange(-10**24, 10**24)])

    for step in range(steps):
        u, v = pick(), pick()
        op = rng.choice(['link', 'link', 'cut', 'cut', 'path', 'set', 'connected'])
        if op == 'cut' and oracle.adj[u] and rng.random() < 0.7:
            v = rng.choice(sorted(oracle.adj[u]))
        if op == 'set':
            emit(op, u, number(), number())
        elif op == 'path':
            emit(op, u, v, number())
        else:
            emit(op, u, v)
        # Every change or failed command is followed by a directed query.
        emit('path', pick(), pick(), number())
        if step % 125 == 0:
            for src in range(1, size + 1):
                for dst in range(1, size + 1):
                    emit('path', src, dst, -13)

    result = invoke('\n'.join(lines) + '\n')
    assert result.returncode == 0, (seed, result.stderr)
    actual = result.stdout.splitlines()
    assert len(actual) == len(expected), (seed, len(actual), len(expected))
    for i, (got, want) in enumerate(zip(actual, expected)):
        assert got == want, (seed, i + 1, lines[size + i + 1], got, want)
    return Counter(x.split()[0] for x in actual)


if __name__ == '__main__':
    demo = invoke((ROOT / 'samples/three.in').read_text())
    assert demo.returncode == 0
    assert demo.stdout == (ROOT / 'samples/three.expected').read_text()
    print('demo=17 outputs matched')
    invalid = [
        ('', ''), ('0\n', ''), ('2\n1 0\n', ''),
        ('1\ntoo few fields\n', ''), ('1\n1 0\npath 1 2 0\n', ''),
        ('1\n1 0\nset 1 0 5\nlink 1\n', 'OK\n'),
        ('1\n1 0\nunknown 1 1\n', ''), ('1\n1 0\ncut a 1\n', ''),
    ]
    for source, prefix in invalid:
        result = invoke(source)
        assert result.returncode == 2 and result.stdout == prefix and '行' in result.stderr
    print(f'malformed={len(invalid)} exit=2 prefix preserved')
    totals = Counter()
    for seed in range(16):
        size = 1 if seed == 0 else 4 + seed
        counts = fuzz(seed, size, 750)
        totals.update(counts)
        print(f'seed={seed:02} n={size} outputs={sum(counts.values())} mismatch=0')
    print(f'total={sum(totals.values())} {dict(sorted(totals.items()))}')
