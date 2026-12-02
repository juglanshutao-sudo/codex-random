"""Exercise the public CLI and independently read both interchange formats."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

def run(*args, rc=0):
    p = subprocess.run([sys.executable, "preservetrace.py", *args], capture_output=True,
                       text=True, check=False)
    assert p.returncode == rc, (args, p.stdout, p.stderr, p.returncode)
    return p

catalog = Path("examples/catalog.xml")
events = Path("examples/events.xml")
query = ["--trace", "object", "barcode", "017"]
d = json.loads(run("--strict", *query, catalog, events).stdout)
assert d == json.loads(Path("evidence/trace.json").read_text())
assert len(d["nodes"]) == 4 and len(d["links"]) == 4 and not d["diagnostics"]
assert sorted(d["distance"].values()) == [0, 1, 2, 2]
assert {r for edge in d["links"] for r in edge["roles"]} == {"source", "outcome", "executing program"}
short = json.loads(run(*query, "--hops", "0", catalog, events).stdout)
assert len(short["nodes"]) == 1 and not short["links"]
rows = list(csv.DictReader(io.StringIO(run("--format", "csv", catalog, events).stdout)))
assert len(rows) == 8
assert sum(json.loads(r["roles"]) == ["source"] for r in rows if r["record"] == "link") == 1
dangling = json.loads(run("--strict", events, rc=1).stdout)
assert len(dangling["diagnostics"]) == 3
assert {e["status"] for e in dangling["links"]} == {"missing"}
run(*query, events, rc=2)
run(catalog, catalog, rc=2)
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / "archivé,reçu.xml"
    path.write_bytes(catalog.read_bytes())
    duplicate = json.loads(run("--strict", path, events, catalog, rc=1).stdout)
    statuses = [e["status"] for e in duplicate["links"]]
    assert statuses.count("ambiguous") == 3 and statuses.count("resolved") == 2
    run(*query, path, events, catalog, rc=2)
    path.write_text(catalog.read_text().replace("barcode", "shelf"))
    diff = json.loads(run("--strict", path, events, rc=1).stdout)
    assert [e["identifier"] for e in diff["links"] if e["status"] == "missing"] == [["barcode", "017"]]
    path.write_text("<!DOCTYPE foo><foo/>")
    assert "DOCTYPE" in run(path, rc=2).stderr
    path.write_text("<record>")
    run(path, rc=2)
    path.write_text('<premis xmlns="info:lc/xmlns/premis-v2"/>')
    run(path, rc=2)
    path.write_text(catalog.read_text().replace("glass-negative</p:objectIdentifierValue>",
                                              "</p:objectIdentifierValue>"))
    incomplete = json.loads(run("--strict", path, rc=1).stdout)
    assert {"no-identity", "malformed-id"} <= {i["code"] for i in incomplete["diagnostics"]}
print("PASS: scoped aliases, bidirectional trace, depth, roles, CSV round-trip, dangling and ambiguous links, invalid input.")

with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / "encoded.xml"
    for encoding in ("X-NONSENSE", "shift_jis"):
        path.write_text(f'<?xml version="1.0" encoding="{encoding}"?><premis/>')
        fail = run(path, rc=2)
        assert not fail.stdout and "Traceback" not in fail.stderr, fail
        assert str(path) in fail.stderr and "encoding" in fail.stderr.lower(), fail

derivative = Path("examples/derivative.xml")
files = [catalog, events, derivative]
def directed(start, direction, *more, inputs=files):
    return json.loads(run("--trace", "object", "local", start,
                          "--direction", direction, *more, *inputs).stdout)
up = directed("access-jpeg", "upstream")
down = directed("glass-negative", "downstream")
assert up == json.loads(Path("evidence/upstream.json").read_text())
assert set(up["nodes"]) == set(down["nodes"]) and len(up["nodes"]) == 5
assert all(up["distance"][k] + down["distance"][k] == 4 for k in up["nodes"])
assert len(up["links"]) == 4 and len(down["links"]) == 4
assert len(directed("access-jpeg", "downstream")["nodes"]) == 1
assert len(directed("master-tiff", "upstream", "--hops", "1")["nodes"]) == 2
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / "role.xml"
    path.write_text(derivative.read_text().replace(">source<", ">custom<"))
    limited = directed("access-jpeg", "upstream", inputs=[catalog, events, path])
    assert len(limited["nodes"]) == 2 and len(limited["links"]) == 1
    path.write_text(derivative.read_text().replace(">master-tiff<", ">access-jpeg<"))
    cycle = directed("access-jpeg", "upstream", "--hops", "999", inputs=[catalog, events, path])
    assert len(cycle["nodes"]) == 2 and len(cycle["links"]) == 2
csv_edges = csv.DictReader(io.StringIO(run("--trace", "object", "local", "access-jpeg",
                                           "--direction", "upstream", "--format", "csv", *files).stdout))
assert sorted(int(r["distance"]) for r in csv_edges if r["record"] == "entity") == list(range(5))
print("PASS: unknown and unsupported XML codecs return 2; two-generation upstream/downstream, role ambiguity, cycle, CSV witness and hop boundary.")
