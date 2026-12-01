"""Validate claim identity, source paths, evidence links and the current batch gallery."""
import json
from catalog import HERE, ROOT, render

claims = json.loads((HERE/"registration.json").read_text())["records"]
assert [r["slot"] for r in claims] == [f"P{i:02}" for i in range(1,17)]
assert [r["claim_sequence"] for r in claims] == list(range(594,610))
assert len({r["project_path"] for r in claims}) == 16
count = 0
for claim in claims:
    folder = ROOT/claim["project_path"]
    file = folder/"project.json"
    if not file.exists():
        continue
    meta = json.loads(file.read_text())
    assert meta["project_id"] == claim["project_id"] and meta["slot"] == claim["slot"]
    assert (folder/"README.md").is_file(), folder
    paths = meta["evidence"]
    assert isinstance(paths,list) and paths, folder
    for path in paths:
        assert (folder/path).exists(), folder/path
    count += 1
assert (HERE/"README.md").read_text() == render()
print(f"16 claim receipts; {count} project records with evidence; gallery matches current records")
