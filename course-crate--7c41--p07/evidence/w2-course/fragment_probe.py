"""Build a normal authoring variation on the shipped 2004 course and inspect its public CLI."""
import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

p = argparse.ArgumentParser()
p.add_argument("project", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--expect-fixed", action="store_true")
a = p.parse_args()
src = a.project.resolve()
out = a.output.resolve()
out.mkdir(exist_ok=True, parents=True)
sample = src / "samples/museum.zip"
with ZipFile(sample) as archive:
    members = {name: archive.read(name) for name in archive.namelist()}
xml = members["imsmanifest.xml"].decode()
# Choose a fragment on an activity (two items share light), preserve a publisher
# fragment on that resource, and check media with an explicit HTML target.
for item, param in (("item-light", "#overview"), ("item-shadow", "#scene"),
                    ("remote", "#gallery")):
    old = f'<item identifier="{item}"'
    assert xml.count(old) == 1
    xml = xml.replace(old, old + f' parameters="{param}"')
xml = xml.replace('href="https://example.org/museum"',
                  'href="https://example.org/museum?lang=en"')
members["imsmanifest.xml"] = xml.encode()
members["course/modules/light/光.html"] += b'<h2 id="red">Red</h2><h2 id="overview">Overview</h2>'
members["course/modules/shadow/start.html"] += b'<h2 id="scene">Scene</h2>'
package = out / "museum-fragments.zip"
with ZipFile(package, "w") as archive:
    for name, data in members.items():
        archive.writestr(ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, compress_type=ZIP_DEFLATED)
formats = {}
for fmt in ("json", "text", "csv"):
    cmd = [sys.executable, "-B", str(src / "course_crate.py"), str(package), "--format", fmt]
    run = subprocess.run(cmd, text=True, capture_output=True)
    assert run.returncode == 0, (run.returncode, run.stderr)
    (out / f"fragments.{fmt}").write_text(run.stdout)
    formats[fmt] = run.stdout
report = json.loads(formats["json"])
rows = {a["item"]: a for a in report["activities"]}
csv_rows = {r["item"]: r for r in csv.DictReader(StringIO(formats["csv"]))}
light_uri = "course/modules/light/%E5%85%89.html?mode=1#red"
expected = {"item-light": light_uri,
            "item-shadow": "course/modules/shadow/start.html#scene",
            "repeat": light_uri,
            "remote": "https://example.org/museum?lang=en#gallery"}
print("Original source SHA256", sha256(sample.read_bytes()).hexdigest())
print("New fixture SHA256", sha256(package.read_bytes()).hexdigest())
print("CLI statuses", json.dumps(report["summary"]), "JSON/text/CSV exits all 0")
mismatches = 0
for item, target in expected.items():
    actual = rows[item]["launch"]
    mismatches += actual != target
    assert csv_rows[item]["launch"] == actual
    assert actual in formats["text"].splitlines()[next(i for i, line in enumerate(formats["text"].splitlines()) if f"[{item}]" in line)+1]
    print(item, "PASS" if target == actual else "FAIL",
          json.dumps({"expected": target, "actual": actual, "actual_fragment": urlsplit(actual).fragment}, ensure_ascii=False))

assert report["summary"] == {"activities": 5, "resources": 5, "errors": 0,
                             "statuses": {"container": 1, "ready": 3, "external": 1}}
assert rows["item-light"]["closure"] == ["light", "common", "credit"]
assert rows["item-shadow"]["closure"] == ["shadow", "common", "credit"]
assert report["resources"]["credit"]["referrers"] == [
    "visitors/item-light", "visitors/item-shadow", "guides/repeat"]
if a.expect_fixed and mismatches:
    raise SystemExit(1)
