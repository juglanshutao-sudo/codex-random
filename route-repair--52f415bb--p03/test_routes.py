import json
from pathlib import Path
import unittest

class RepairTests(unittest.TestCase):
    def test_bridge_disconnect_reopen(self):
        from routes import Grid, LPA, dijkstra, astar, validate_path
        spec = json.loads(Path('examples/bridge.json').read_text())
        graph = Grid(spec)
        planner = LPA(graph)
        for changes, expected in zip([[]] + [x['set'] for x in spec['events']], [3, None, 3, 4]):
            touched = graph.apply(changes)
            for answer in (planner.run(touched), astar(graph), dijkstra(graph)):
                self.assertEqual(answer.cost, expected)
                validate_path(graph, answer)

    def test_all_square_topologies_match_simple_path_enumeration(self):
        from routes import Grid, LPA, validate_path
        edges = [(0,1,2), (1,3,1), (0,2,1), (2,3,3)]
        for start in range(4):
            for goal in range(4):
                g = Grid(dict(width=2,height=2,start=start,goal=goal,edges=[]))
                p = LPA(g)
                for mask in range(16):
                    edits = [(a,b,w if mask & (1 << i) else None)
                             for i,(a,b,w) in enumerate(edges)]
                    result = p.run(g.apply(edits))
                    values = []
                    def visit(v, seen, cost):
                        if v == goal:
                            values.append(cost)
                            return
                        for n,w in g.adj[v].items():
                            if n not in seen:
                                visit(n, seen | {n}, cost + w)
                    visit(start, {start}, 0)
                    self.assertEqual(result.cost, min(values, default=None))
                    validate_path(g,result)

    def test_invalid_batch_atomic(self):
        from routes import Grid
        g = Grid(dict(width=3,height=1,start=0,goal=2,edges=[[0,1,1],[1,2,3]]))
        for bad in ([[0,1,None],[1,2,-1]], [[0,1,2],[1,0,3]], [[0,2,1]]):
            with self.assertRaises(ValueError):
                g.apply(bad)
            self.assertEqual(g.adj[0],{1:1})

    def test_generated_trace_replays_deterministically(self):
        from traces import make_trace
        from study import replay, digest
        spec = make_trace("bridge", 17)
        self.assertEqual(digest(spec),digest(make_trace("bridge", 17)))
        steps = list(replay(spec))
        self.assertEqual(len(steps),13)
        self.assertIsNone(steps[1][0]['cost'])
        self.assertEqual(steps[0][0]['cost'],steps[2][0]['cost'])

if __name__ == '__main__':
    unittest.main()
