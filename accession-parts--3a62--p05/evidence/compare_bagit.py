"""Optional external reference check; install bagit==1.9.0 to replay."""
import json
import shutil
import tempfile
from importlib.metadata import version
from pathlib import Path

import bagit

here = Path(__file__).resolve().parents[1]
samples = here / "samples"
with tempfile.TemporaryDirectory() as temp:
    damaged = Path(temp) / "damaged"
    shutil.copytree(samples / "field-notes-01", damaged)
    (damaged / "data/register.csv").write_bytes(b"corrupt")
    cases = [samples / "field-notes-02", samples / "field-notes-02", damaged, samples / "field-notes-01"]
    rows = []
    for case in cases:
        try:
            bagit.Bag(str(case)).validate()
            decision = "valid"
        except bagit.BagValidationError:
            decision = "invalid"
        rows.append({"directory": case.name, "single_bag_decision": decision})
    assert [r["single_bag_decision"] for r in rows] == ["valid", "valid", "invalid", "valid"]
    print(json.dumps({"bagit_version": version("bagit"), "observations": rows}, indent=2))
