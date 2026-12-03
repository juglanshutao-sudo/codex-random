"""Exercise the public CLI, and independently enumerate individual coverage."""
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from checker import verify_cover
from matching import solve
from odd_islands import cover


def run_cli(folder, *args, ok=True):
    result = subprocess.run([sys.executable, "-B", str(folder / "odd_islands.py"), *args],
                            cwd=folder, capture_output=True, text=True)
    if ok:
        assert result.returncode == 0 and not result.stderr, result.stderr
    else:
        assert result.returncode == 2 and not result.stdout, result
    return result.stdout if ok else result.stderr.strip()


def save(folder, name, data):
    (folder / name).write_text(json.dumps(data), encoding="utf-8")


def public_cli(folder):
    # Run the verifier and exchange with no optimizer module installed.
    for module in ("odd_islands.py", "graphio.py", "checker.py"):
        shutil.copy(ROOT / module, folder / module)
    center, leaf1, leaf2, leaf3 = 'Z\u2028D', 'A、B', '无', '"lead\\x"'
    graph_data = {"vertices": [center, leaf1, leaf2, leaf3, 'L\u2029K'],
                  "edges": [[center, leaf] for leaf in (leaf1, leaf2, leaf3)]}
    save(folder, 'g.json', graph_data)
    cert = json.loads(run_cli(ROOT, "solve", str(folder / 'g.json')))
    save(folder, 'c.json', cert)
    output = run_cli(folder, "explain", "g.json", "c.json")
    assert '\u2028' not in output and '\u2029' not in output
    assert r'\u2028' in output and r'\u2029' in output
    lists = [json.loads(line.split('：', 1)[1]) for line in output.splitlines() if '：' in line]
    expected = cert["matching"] + [cert["unmatched"], cert["barrier"]]
    expected += [part["vertices"] for part in cert["components"]]
    assert lists == expected
    assert any('无' in group for group in lists)
    print('V2 roster roundtrip: pair, unmatched, barrier, components; Unicode separators escaped')
    print(output.strip())

    # Three-vertex path: either leaf can appear with the middle in an optimum.
    path = {"vertices": ["a", "b", "-c"], "edges": [["a","b"],["b","-c"]]}
    save(folder, 'g.json', path)
    cert = json.loads(run_cli(ROOT, "solve", str(folder / 'g.json')))
    save(folder, 'c.json', cert)
    for person in path["vertices"]:
        report = json.loads(run_cli(folder, "cover", "g.json", "c.json", "--", person))
        save(folder, 'p.json', report)
        summary = json.loads(run_cli(folder, "verify-cover", "g.json", "p.json", "--", person))
        assert summary['pairs'] == 1 and summary['outcome'] == 'covered'
        if person in cert["unmatched"]:
            assert cert["matching"] != report["certificate"]["matching"]
            print('V3 three-vertex path exchange:', cert["matching"], '->', report["certificate"]["matching"])
        assert report["certificate"]["matching"] == cert["matching"] or person in cert["unmatched"]
    err = run_cli(folder, "cover", "g.json", "c.json", "unknown", ok=False)
    print('rejected unknown participant:', err)
    run_cli(folder, "verify-cover", "g.json", "p.json", 'a', ok=False)
    # Keep the full optimum certificate but claim coverage of an unmatched person.
    forged = {"format":"odd-islands/cover/1", "person":cert["unmatched"][0],
              "outcome":"covered", "certificate":cert}
    save(folder, 'p.json', forged)
    run_cli(folder, "verify-cover", "g.json", "p.json", "--", forged['person'], ok=False)
    forged["outcome"] = "isolated"
    save(folder, 'p.json', forged)
    run_cli(folder, "verify-cover", "g.json", "p.json", "--", forged['person'], ok=False)
    invalid = {**cert, "matching":[]}
    save(folder, 'bad.json', invalid)
    run_cli(folder, "cover", "g.json", "bad.json", 'a', ok=False)
    print('rejected wrong name, uncovered witness, false isolation, invalid input certificate')
    tri = {"vertices": ["a","b","c","d"], "edges": [["a","b"], ["b","c"], ["c","a"]]}
    save(folder, 'g.json', tri)
    cert = json.loads(run_cli(ROOT, "solve", str(folder / 'g.json')))
    save(folder, 'c.json', cert)
    for name in tri["vertices"]:
        report = json.loads(run_cli(folder, "cover", "g.json", "c.json", name))
        save(folder, 'p.json', report)
        checked = json.loads(run_cli(folder, "verify-cover", "g.json", "p.json", name))
        assert checked['outcome'] == ('isolated' if name == 'd' else 'covered')
        assert (checked['partner'] is None) == (name == 'd')
    print('V3 triangle + isolate: a, b, c covered; d isolated')


def exhaustive():
    total = 0
    for n in range(6):
        labels = list(map(str, range(n)))
        all_edges = list(itertools.combinations(labels, 2))
        for mask in range(1 << len(all_edges)):
            graph = {v: set() for v in labels}
            edges = [edge for i, edge in enumerate(all_edges) if mask & (1 << i)]
            for a, b in edges:
                graph[a].add(b)
                graph[b].add(a)
            # Enumerate disjoint edge sets in decreasing order of cardinality.
            for size in range(n // 2, -1, -1):
                maximum_cover = set()
                found = False
                for pairs in itertools.combinations(edges, size):
                    covered = {v for pair in pairs for v in pair}
                    if len(covered) == 2 * size:
                        maximum_cover |= covered
                        found = True
                if found:
                    break
            cert = solve(graph)
            for person in labels:
                summary = verify_cover(graph, cover(graph, cert, person), person)
                assert summary["pairs"] == size and (summary["outcome"] == "covered") == (person in maximum_cover)
                total += 1
    print('individual queries compared with enumerated optima through n=5:', total)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        public_cli(Path(tmp))
    exhaustive()
