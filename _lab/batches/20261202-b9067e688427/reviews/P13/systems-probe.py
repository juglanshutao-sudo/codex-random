"""Usage: python -B systems-probe.py PROJECT."""
import functools, itertools, json, random, subprocess, sys, tempfile
from pathlib import Path
project = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(project))
from matching import solve
from checker import verify
from graphio import parse_graph

def exact(graph):
    @functools.lru_cache(None)
    def take(remaining):
        if not remaining:
            return 0
        v = min(remaining)
        rest = remaining - {v}
        return max([take(rest)] + [1 + take(rest - {w}) for w in rest & graph[v]])
    return take(frozenset(graph))

rng = random.Random(20261213)
for i in range(100):
    n = rng.randrange(7, 17)
    labels = list(map(str, range(n)))
    p = rng.choice([.05, .18, .35, .60, .85])
    graph = parse_graph(dict(vertices=labels, edges=[list(e) for e in itertools.combinations(labels, 2) if rng.random() < p]))
    cert = solve(graph)
    assert verify(graph, cert)['pairs'] == exact(graph)
print("100 generated 7–16-vertex graphs against independent cached set-packing oracle: PASS")
def cli(*args):
    return subprocess.run([sys.executable,'-B',str(project/'odd_islands.py'), *map(str,args)], capture_output=True)
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    graph = path/'graph.json'
    cert = path/'cert.json'
    data = dict(vertices=['A、B','C','Z\u2028D'], edges=[])
    graph.write_text(json.dumps(data))
    solved = cli('solve',graph)
    assert solved.returncode == 0
    cert.write_bytes(solved.stdout)
    result = cli('explain',graph,cert)
    assert result.returncode == 0
    print('display boundary:',repr([line for line in result.stdout.decode().split('\n') if line.startswith('本次')][0]))
    assert json.loads(cert.read_text())['unmatched'] == sorted(data['vertices'])
    example = project/'examples/club.json'
    cert.write_bytes(cli('solve',example).stdout)
    assert json.loads(cli('verify',example,cert).stdout)['pairs'] == 5
    data = json.loads(cert.read_text())
    data['matching'][0][1] = data['matching'][0][0]
    cert.write_text(json.dumps(data))
    rejected = cli('verify',example,cert)
    assert rejected.returncode == 2 and not rejected.stdout
    print("public solve/explain/verify; forged self-match:",rejected.returncode,rejected.stderr.decode().strip())
