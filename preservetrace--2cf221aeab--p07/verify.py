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
