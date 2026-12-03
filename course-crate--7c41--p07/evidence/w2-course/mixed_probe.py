"""Check ordinary authoring routes against the published IMS CP 1.1.4 §4.2."""
from io import StringIO
import csv
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo

project, out = map(lambda x: Path(x).resolve(), sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
base = "course/modules/light/%E5%85%89.html"
cases = [
    ("query-only", "?mode=1", "?lang=en", "?mode=1&lang=en"),
    ("both-supplied-by-item", "", "view=a%23b#ch2", "?view=a%23b#ch2"),
    ("query-then-item-both", "?mode=1", "?lang=en#it", "?mode=1&lang=en#it"),
    ("resource-fragment-item-query", "#red", "?lang=en", "#red?lang=en"),
    ("resource-both-item-query", "?mode=1#red", "?lang=en", "?mode=1#red&lang=en"),
    ("resource-both-item-both", "?mode=1#red", "?lang=en#it", "?mode=1#red&lang=en#it"),
    ("resource-empty-query-item-fragment", "?", "#it", "?#it"),
    ("resource-fragment-item-fragment", "?mode=1#red", "#it", "?mode=1#red"),
]
with ZipFile(project / "samples/museum.zip") as z:
    members = {name: z.read(name) for name in z.namelist()}
root = ET.fromstring(members["imsmanifest.xml"])
ns = {"cp": root.tag.split("}")[0][1:]}
item = root.find(".//cp:item[@identifier='item-light']", ns)
resource = root.find(".//cp:resource[@identifier='light']", ns)
observations = []
for label, suffix, params, expected in cases:
    resource.set("href", "%E5%85%89.html" + suffix)
    item.set("parameters", params)
    members["imsmanifest.xml"] = ET.tostring(root, encoding="utf-8")
    path = out / (label + ".zip")
    with ZipFile(path, "w") as z:
        for name, data in members.items():
            z.writestr(ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data)
    actuals = {}
    for fmt in ("json", "csv", "text"):
        result = subprocess.run([sys.executable, "-B", str(project/"course_crate.py"),
                                 str(path), "--format", fmt], capture_output=True, text=True)
        assert result.returncode == 0 and not result.stderr, result.stderr
        if fmt == "json":
            report = json.loads(result.stdout)
            row = next(r for r in report["activities"] if r["item"] == "item-light")
            assert row["status"] == "ready"
            actuals[fmt] = row["launch"]
        elif fmt == "csv":
            row = next(r for r in csv.DictReader(StringIO(result.stdout)) if r["item"] == "item-light")
            actuals[fmt] = row["launch"]
        else:
            lines = result.stdout.splitlines()
            line = next(i for i, line in enumerate(lines) if "[item-light]" in line)
            actuals[fmt] = lines[line+1].strip().split("  |  ")[0]
    assert len(set(actuals.values())) == 1
    observations.append(dict(case=label, href=resource.get("href"), parameters=params,
                             ims_literal=base+expected, actual=actuals, matches=actuals["json"]==base+expected))
print(json.dumps(observations,indent=2))
