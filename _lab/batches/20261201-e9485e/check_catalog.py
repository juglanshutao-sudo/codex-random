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

roles = json.loads((HERE/"roles.json").read_text())
if all("reviewed_code_commit" in entry for entry in roles.values()) and count == 16:
    signed = 0
    for claim in claims:
        slot = claim["slot"]
        record = roles[slot]
        project = ROOT/claim["project_path"]
        meta = json.loads((project/"project.json").read_text())
        assert record["owner"] == claim["owner"]
        reviewers = {name.partition(":")[0] for name in record["independent_reviews"]}
        needed = 3 if int(slot[1:]) <= 4 else 1
        assert len(reviewers) >= needed and claim["owner"].split("/")[-1] not in reviewers, slot
        reports = record["review_reports"]
        represented = {path.split("/")[-1].split(".")[0].split("-")[0] for path in reports}
        assert represented == reviewers and reports == meta["independent_reviews"], slot
        assert all((project/path).is_file() for path in reports), slot
        assert (project/meta["demo"]).is_file() and meta["run"], slot
        sha = record["reviewed_code_commit"]
        log = (HERE/record["clean_verification"]).read_text()
        assert sha == meta["reviewed_code_commit"] and f"Reviewed code {sha}" in log, slot
        assert log.rstrip().endswith("Exit 0") and meta["version"] == "V3", slot
        signed += len(reviewers)
    print(f"{signed} independent reviewer assignments checked; 16 clean verification records")
