"""Independent sequential graph oracle. Run with a built CLI as argv[1]."""
from collections import deque
from itertools import combinations_with_replacement
from pathlib import Path
import json
import random
import subprocess
import sys
import unittest

BIN = str(Path(sys.argv.pop(1)).resolve())
ROOT = Path(__file__).resolve().parents[1]

def invoke(data):
    return subprocess.run([BIN], input=data, capture_output=True, timeout=15)

def document(n, events):
    return ("vertices " + str(n) + "\n" + "".join(" ".join(map(str, row)) + "\n" for row in events)).encode()

def reach(start, live):
    neighbors = {}
    for _, a, b in live.values():
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)
    seen = {start}
    queue = deque([start])
    while queue:
        for v in neighbors.get(queue.popleft(), ()):
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return seen

class HistoryTests(unittest.TestCase):
    def check_history(self, n, events):
        result = invoke(document(n, events))
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = iter(map(json.loads, result.stdout.splitlines()))
        live = {}
        births = queries = 0
        for tick, event in enumerate(events):
            op = event[0]
            if op == "add":
                live[event[1]] = (tick, event[2], event[3])
                births += 1
                continue
            if op == "del":
                del live[event[1]]
                continue
            _, u, v = event
            row = next(rows)
            queries += 1
            side = reach(u, live)
            groups = {min(reach(i, live)) for i in range(n)}
            expected = (tick, op, u, v, v in side, len(side), len(groups), len(live))
            fields = ('t', 'query', 'u', 'v', 'connected', 'size_u', 'components', 'active')
            self.assertEqual(tuple(row[k] for k in fields), expected)
            if op == "path" and v in side:
                steps = row['path']
                cursor = u
                visited = {cursor}
                for edge in steps:
                    birth, a, b = live[edge['id']]
                    self.assertEqual(edge['add'], birth)
                    self.assertIn(cursor, (a, b))
                    cursor = b if cursor == a else a
                    self.assertNotIn(cursor, visited)
                    visited.add(cursor)
                self.assertEqual(cursor, v)
            elif op == "path":
                self.assertEqual(row['cut'], sorted(side))
        stats = next(rows)['summary']
        self.assertEqual((stats['events'], stats['lifetimes'], stats['queries']), (len(events), births, queries))
        self.assertEqual(stats['merges'], stats['rollbacks'])
        self.assertGreaterEqual(stats['placements'], stats['merges'])
        self.assertEqual(list(rows), [])

    def test_parallel_loop_cancel_reuse_isolation(self):
        self.check_history(5, [
            ('add','p',0,1), ('add','q',1,0), ('add','loop',2,2), ('path',0,1),
            ('del','p'), ('path',1,0), ('del','q'), ('path',0,1), ('add','q',1,2),
            ('del','q'), ('ask',0,2), ('path',2,2), ('ask',4,2)])

    def test_exhaustive_small_histories(self):
        # At each step every slot can be removed or (when absent) assigned
        # any of the three possible endpoint pairs on two vertices.
        events = []
        count = 0
        pairs = list(combinations_with_replacement(range(2), 2))
        def visit(active, depth):
            nonlocal count
            events.append(('path',0,1))
            count += 1
            if depth == 4:
                return
            for key in ('a','b'):
                if key in active:
                    pair = active.pop(key)
                    events.append(('del',key))
                    visit(active, depth+1)
                    active[key] = pair
                    events.append(('add', key, *pair))
                else:
                    for pair in pairs:
                        active[key] = pair
                        events.append(('add',key,*pair))
                        visit(active,depth+1)
                        del active[key]
                        events.append(('del',key))
        visit({},0)
        self.assertEqual(count, 391)
        self.check_history(2, events)

    def test_random_multigraph(self):
        rng = random.Random(0x1A1F)
        events, active = [], set()
        for i in range(2500):
            k = f"w{rng.randrange(35)}"
            if rng.random() < 0.48:
                if k in active:
                    active.remove(k)
                    events.append(('del',k))
                else:
                    active.add(k)
                    events.append(('add',k,rng.randrange(12),rng.randrange(12)))
            else:
                events.append((rng.choice(('ask','path')),rng.randrange(12),rng.randrange(12)))
        self.check_history(12, events)

    def test_atomic_errors(self):
        for bad in [b'', b'vertices 100001', b'vertices 3\nask 1 3',
                    b'vertices 2\nask 1 0\ndel absent', b'vertices 2\nadd a 0 1\nadd a 1 1',
                    b'vertices -1', b'vertices 2\nask -0 1', b'vertices 1\nadd \\ 0 0',
                    b'vertices 2\nask 0 1 extra', b'vertices 2\nwho 0 1', b'#' * 4097,
                    b'#\n' * (2**21) + b'!', b'vertices 2\n' + b'ask 0 0\n' * 100001]:
            with self.subTest(data=bad[:40]):
                p = invoke(bad)
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertEqual(p.stdout, b'')
                self.assertTrue(p.stderr)

    def test_witness_budget_exact_and_one_more(self):
        # For a disconnected query on a 256-vertex chain, visit every vertex
        # once and each of the 255 undirected forest edges twice.
        chain = [('add', str(i), i, i + 1) for i in range(255)]
        whole, leftover = divmod(2000000, 256 + 2 * 255)
        events = chain + [('path', 0, 256)] * whole + [('path', 256, 256)] * leftover
        result = invoke(document(257, events))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout.splitlines()[-1])['summary']['witness_work'], 2000000)
        result = invoke(document(257, events + [('path', 256, 256)]))
        self.assertEqual((result.returncode, result.stdout), (2, b''))
        self.assertIn(b'witness work', result.stderr)

    def test_exact_input_limits(self):
        prefix = b'vertices 100000\nask 99999 99999\n'
        padding, extra = divmod(4 * 1024 * 1024 - len(prefix), 4097)
        source = prefix + (b'#' * 4096 + b'\n') * padding + b'#' * extra
        result = invoke(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout.splitlines()[0])['components'], 100000)
        result = invoke(b'vertices 1\n' + b'add e 0 0\ndel e\n' * 50000)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['summary']['events'], 100000)

    def test_file_and_stdin_sample_agree(self):
        source = ROOT / 'examples' / 'relay.wire'
        file_result = subprocess.run([BIN, str(source)], capture_output=True, timeout=15)
        stream_result = invoke(source.read_bytes())
        self.assertEqual(file_result.returncode, 0, file_result.stderr)
        self.assertEqual(file_result.stdout, stream_result.stdout)
        self.assertEqual(stream_result.stdout, (ROOT / 'examples' / 'relay.jsonl').read_bytes())

    def test_comment_adjacent_to_operand(self):
        result = invoke(b'vertices 2\nask 0 1#extra words')
        self.assertEqual(result.returncode, 0, result.stderr)
        first = json.loads(result.stdout.splitlines()[0])
        self.assertEqual((first['t'], first['query'], first['v']), (0, 'ask', 1))

    def test_empty_and_crlf(self):
        self.check_history(0, [])
        result = invoke(b'# setup\r\nvertices 1 # one\r\npath 0 0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout.splitlines()[0])['path'], [])

if __name__ == '__main__':
    unittest.main()
