"""Branched large forests checked by the independent adjacency-list evaluator."""
import random
import subprocess
import sys

from verify import MOD, ROOT, Reference


def component(adj, start):
    seen = {start}
    stack = [start]
    while stack:
        for v in adj[stack.pop()]:
            if v not in seen:
                stack.append(v)
                seen.add(v)
    return sorted(seen)


def main():
    n, rounds, seed = 4096, 24, 68221
    rng = random.Random(seed)
    functions = [((2, 3, -1, 5)[i % 4], (i * 37) % 41 - 20) for i in range(n)]
    ref = Reference(functions)
    lines = [str(n)] + [f'{a} {b}' for a, b in functions]
    expected = []
    edges = []
    counts = {'pairs': 0, 'different_intercepts': 0, 'witnesses': 0,
              'witness_vertices': 0, 'max_witness': 0}

    def emit(op, *args):
        lines.append(' '.join(map(str, (op, *args))))
        if op == 'trace':
            u, v, x = args
            route = ref.route(u, v)
            if route is None:
                expected.append('DISCONNECTED')
                return
            steps = []
            for vertex in route:
                a, b = ref.functions[vertex]
                x = (a * x + b) % MOD
                steps.append(f'{vertex}={x}')
            expected.append('TRACE ' + ' '.join(steps))
            counts['witnesses'] += 1
            counts['witness_vertices'] += len(route)
            counts['max_witness'] = max(counts['max_witness'], len(route))
        else:
            expected.append(ref.step(op, *args))

    def pair(u, v, x, witness=False):
        emit('path', u, v, x)
        forward = expected[-1].split()
        emit('path', v, u, x)
        backward = expected[-1].split()
        assert forward[0] == backward[0] == 'AFFINE'
        assert forward[1] == backward[1]  # Scalar multipliers commute.
        counts['pairs'] += 1
        counts['different_intercepts'] += forward[2] != backward[2]
        if witness:
            emit('trace', u, v, x)
            emit('trace', v, u, x)

    for v in range(2, n + 1):
        # These are known fresh vertices; avoid BFS while generating the initial chain.
        ref.adj[v - 1].add(v)
        ref.adj[v].add(v - 1)
        lines.append(f'link {v-1} {v}')
        expected.append('OK')
        edges.append((v - 1, v))
    pair(1, n, 7, True)
    pair(n // 2, n // 2, -3, True)
    highest_degree = 2
    for turn in range(rounds):
        edge_pos = rng.randrange(len(edges))
        u, v = edges[edge_pos]
        emit('cut', u, v)
        emit('cut', v, u)
        emit('connected', u, v)
        emit('path', u, v, -1)
        emit('trace', v, u, 5)
        left, right = component(ref.adj, u), component(ref.adj, v)
        # Pick internal positions on different sides to turn a chain into a branched tree.
        a, b = rng.choice(left), rng.choice(right)
        emit('link', a, b)
        edges[edge_pos] = (a, b)
        highest_degree = max(highest_degree, len(ref.adj[a]), len(ref.adj[b]))
        emit('link', u, v)
        emit('set', a, 0 if turn % 5 == 0 else -3, turn - 9)
        pair(u, v, 7 - turn, True)
        pair(a, b, turn, True)
        for _ in range(6):
            pair(rng.randint(1, n), rng.randint(1, n), turn + 13)
    result = subprocess.run([sys.executable, '-B', str(ROOT / 'forest.py')],
                            input='\n'.join(lines) + '\n', text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    actual = result.stdout.splitlines()
    assert len(actual) == len(expected), (len(actual), len(expected))
    for i, (got, want) in enumerate(zip(actual, expected), 1):
        assert got == want, (i, lines[n + i], got[:100], want[:100])
    assert highest_degree > 2 and counts['max_witness'] == n
    assert counts['different_intercepts'] > counts['pairs'] // 2
    print(f'n={n} seed={seed} rewires={rounds} max_degree={highest_degree}')
    print(' '.join(f'{key}={value}' for key, value in counts.items()))
    print(f'outputs={len(expected)} mismatch=0')


if __name__ == '__main__':
    main()
