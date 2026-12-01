# Independent release packaging check for 20261201-891262b57f

Reviewed the 16 project directories and the unified catalogue in the release checkout on 2026-12-01, while final metadata was being published. The initial inspection included candidate 366c4bb5548791cb9ac1db191b69fff1d8b399ca. The updated report and catalogue both regenerated identically in the later checkout at 4a01c3f756b2c91a2dc778e00d75d2776ad78847. This is a packaging inspection, separate from the project reviewers' acceptance and the coordinator's remote-save check.

## Verified

All 16 slots have separate project roots, different owners, instructions, code, examples, evidence, and V0–V3 records. The initial scan resolved all 486 relative Markdown links and 18 HTML src/href attributes in the projects, batch and shared entry pages. All 16 catalogue records had matching project.json SHA-256 and matching published fields. Four ZIP archives passed CRC validation and 16 gzip archives fully decompressed. The later checkout contained 42 readable PNGs, five parseable SVGs, four readable PDFs, and 129 parseable JSON files. All 12 P02 evidence hashes matched the archived files.

I ran representative public commands for all 12 CLI/research projects in independent temporary copies using Python 3.12.14. These are individual runnable demonstrations, not full repetitions of the large research studies.

| Slot | Exercised entry | Observed outcome |
| --- | --- | --- |
| P01 | `experiment.py case --family concentrated --span 16 --seed 0 --order shuffled` | Case report, exit 0 |
| P02 | `score.py score evidence/octave-example.wav` | Pitch-risk rows, exit 0 |
| P03 | `silhouette.py compare --family flute --variant 3 --out results` | One-mesh comparison, exit 0 |
| P04 | `experiment.py --out results --grids 8 --spreads 0 2 --seeds 2 --cap 100 --bootstrap 100` | Small experiment completed, exit 0 |
| P05 | `spool_plan.py examples/spools.csv examples/jobs.csv` | Assignment report, exit 0 |
| P06 | `clocktrail.py --photos samples/photos.csv --anchors samples/anchors.csv --gpx samples/transect.gpx --out results` | Photo positions and review output, exit 0 |
| P07 | `ledger.py examples/delivery.csv examples/profiles.json results` | Example QC batch completed with the documented exit 1 for required review |
| P08 | `audit.py examples/source.ttf examples/equivalent.woff examples/phrases.tsv results` | Font-release verification, exit 0 |
| P13 | `forge.py compare examples/triangle.json 5 --trace` | Comparison trace, exit 0 |
| P14 | `witness.py examples/expression.json --forest id + id '*' id` | Forest output, exit 0 |
| P15 | `strata.py evidence/example.db scan` | Key-value scan, exit 0 |
| P16 | `foundry.py examples/press-note.txt --width 18 --json` | Paragraph result, exit 0 |

I loaded P08's V3 proof and P09–P12's index pages from separate temporary copies in Chromium over loopback with non-loopback page requests blocked. All five initialized with titles and controls (2, 30, 48, 14 and 49 buttons respectively), zero failed requests, zero HTTP errors and zero unhandled page errors. This tested startup. The operated flows are in each project's independent review. The managed browser rejected the attempted direct file URL with ERR_BLOCKED_BY_ADMINISTRATOR before it reached the document.

For research P01–P04 I matched the three independent identifiers, report paths and exact candidate SHA in project.json, review index and each detailed report. Each identifies the common reviewed commit efcdd596e4351cc03fce1030203e28e9b51252a7. I compared SHA-256 for every file in the methods reviewer's independently reconstructed candidate trees (31, 37, 28 and 48 files). All implementation, tests, experiment records, protocol and author documentation were byte-identical in delivery. The subsequent changes were project.json and review documents and probes. The four projects contain literature, methods and reproduction reports from three distinct agents independent of the implementation owners.

The four practical projects distinguish a documented need from product adoption. P05 cites a specific PrusaSlicer issue containing the 6.47 g estimate plus practical Spoolman and FilamentManager uses. P06 cites the digiKam, ExifTool and GPSBabel workflows, and separates its 17 public GPS observations from simulated camera/check data. P07 uses the EBU R 128 delivery requirement, public tools and local cross-meter verification. P08 uses documented font release and shaping tools, a licensed DejaVu font and a five-script trial. None of these four claims a direct user interview or measured market demand. Asset examples and limitations are documented per project. P01 explicitly reserves independent distribution licensing. P04/P13–P15 lacked a separate original-code grant, and the updated batch README now states that explicitly. P06 gives attribution for the extracted numerical observations and limits its MIT grant to its own material. P08 includes the source font license.

## Final traceability verification

Signed by the independent batch packaging auditor `/root/delivery_audit`, 2026-12-01 UTC, against development revision `fc8706d854c133f150661c2206523bcfd4dc2105`. I reran the Python checks below verbatim and the shared catalogue's read-only regeneration check. The final scan covered 88 Markdown documents, 562 local Markdown links and 18 local HTML references. All targets resolved. The report matched its renderer, all 16 catalogue record hashes matched project.json, and all 24 independent review entries cited a full verified revision present in the corresponding detailed report. Project metadata reports 16 accepted slots, four research and four evidenced-demand qualifications. P08 now runs its public audit operation, P09/P10/P12 use the tested loopback entry, and P15's own README clarifies its original-code licensing boundary. I found no remaining packaging finding in this revision. Remote integration and remote verification remain with the coordinator.

## Findings resolved during inspection

- The public harness initially omitted the P12 V3 strategy oracle and P09/P12 separate viewport flows. The later harness includes all three. P10's main browser test itself imports and executes its exchange workflow.
- P08's manifest originally named the developer control suite as its default run command. It now uses the public audit command that directly produces the user's proof and succeeded in isolation.
- P09, P10 and P12 originally used a manifest run entry asking the reader to open the HTML file. Under the managed Chromium policy that entry was blocked. Serving the project directory over loopback worked for all three, with no external dependency. Their manifest commands and individual READMEs now provide the server invocation.
- The batch and root READMEs link the report and the batch README clarifies the original-code licensing boundaries. A catalogue regeneration after the four manifest-command changes restored matching metadata hashes for every slot.

## Reproduce the archive and index checks

Run from the release repository root. The harness writes logs to a fresh user-specified directory. Browser regressions need the project-documented test dependencies, including Chromium, Playwright, PyMuPDF and Pillow for P10, and pypdf and Pillow for P11. A loopback socket must be available.

```sh
python -B _lab/catalog/build.py --check
python -B _lab/batches/20261201-891262b57f/check_release.py --complete
python -B _lab/batches/20261201-891262b57f/reproduce.py --browser --out /tmp/891262b57f-new-test-logs
```

```python
import gzip
import hashlib
import json
import re
import runpy
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
from html.parser import HTMLParser

root = Path.cwd()
batch = root / "_lab/batches/20261201-891262b57f"
projects = sorted(root.glob("*--891262b57f--p??"))
assert len(projects) == 16
catalog = {r["path"]: r for r in json.loads((root / "_lab/catalog/projects.json").read_text())}
assert runpy.run_path(str(batch / "build_report.py"))["render"]() == (batch / "report.md").read_text()
assert re.findall(r"^\| (P\d\d) \|", (batch / "report.md").read_text(), re.M) == [f"P{i:02d}" for i in range(1,17)]
def link(owner, raw):
    href = urlsplit(raw.strip("<>"))
    if href.path and not href.netloc and not href.scheme:
        assert (owner.parent / unquote(href.path)).exists(), (owner, raw)
class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src", "poster"):
                link(self.owner, value)
docs = [root / "README.md", root / "_lab/catalog/README.md", *batch.rglob("*.md")]
for project in projects:
    meta_path = project / "project.json"
    meta = json.loads(meta_path.read_text())
    assert catalog[project.name]["source_sha256"] == hashlib.sha256(meta_path.read_bytes()).hexdigest()
    for key in ("demo", "evidence", "review", "screenshot"):
        if meta.get(key):
            assert (project / meta[key]).exists()
    for review in meta.get("independent_reviews", []):
        assert review["verified_revision"] in (project / review["report"]).read_text()
    for archive in project.rglob("*.zip"):
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
    for archive in project.rglob("*.gz"):
        with gzip.open(archive) as f:
            f.read()
    for page in project.rglob("*.html"):
        parser = Links()
        parser.owner = page
        parser.feed(page.read_text())
    docs.extend(project.rglob("*.md"))
for doc in docs:
    source = re.sub(r"^```.*?^```[^\n]*", "", doc.read_text(), flags=re.M | re.S)
    for match in re.finditer(r'\[[^\]\n]*\]\(([^)\n ]+)\)|\b(?:href|src)="([^"]+)"', source):
        link(doc, match.group(1) or match.group(2))
```
