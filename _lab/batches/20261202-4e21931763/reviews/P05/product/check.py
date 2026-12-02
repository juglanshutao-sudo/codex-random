"""Run in any directory with one argument pointing to an unpacked frozen P05."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree as ET

project = Path(sys.argv[1]).resolve()
cli = [sys.executable, "-B", str(project / "section.py")]
def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))

with tempfile.TemporaryDirectory() as temp:
    top = Path(temp)
    manifest = project / "examples/deer-creek/section.json"
    obs = project / "examples/deer-creek/observations.csv"
    shown = rows(project / "examples/deer-creek/published.csv")
    source = rows(obs)
    result = top / "result"
    cmd = cli + [manifest, obs, "--out", result]
    subprocess.run(cmd, check=True, capture_output=True)
    saved = rows(result / "stations.csv")
    stats = json.loads((result / "summary.json").read_text())
    assert len(saved) == len(source) == len(shown) == 30
    assert stats["inputs"]["observations_sha256"] == hashlib.sha256(obs.read_bytes()).hexdigest()
    assert stats["inputs"]["section_sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()
    expected_flows = []
    expected_areas = []
    for i, (s, actual, printed) in enumerate(zip(source, saved, shown)):
        prev = source[max(i - 1, 0)]
        nxt = source[min(i + 1, len(source) - 1)]
        width = abs(D(nxt["position"]) - D(prev["position"])) / 2
        readings = [D(s[k]) for k in ("v02", "v06", "v08", "vmean") if s[k]]
        volume = width * D(s["depth"]) * (sum(readings) / len(readings) if readings else 0)
        expected_flows.append(volume)
        expected_areas.append(width * D(s["depth"]))
        assert s["station"] == actual["station"] == printed["station"]
        assert int(actual["source_line"]) == i + 2
        assert D(actual["width"]) == width and D(actual["flow"]) == volume
    largest = max(abs(v - D(p["flow_cfs"])) for v, p in zip(expected_flows, shown))
    assert largest < D(".0005")
    assert sum(expected_flows) == D(str(stats["summary"]["net_flow"]))
    print("30 station IDs, source lines, Decimal widths and discharges verified.")
    print("Total ft³/s", sum(expected_flows), "wet area ft²", sum(expected_areas), "maximum discrepancy from rounded print", largest)
    for file in ("stations.csv", "summary.json", "section.svg"):
        assert (result/file).read_bytes() == (project/"evidence/deer-creek"/file).read_bytes()
    assert ET.parse(result/"section.svg").getroot().tag.endswith("svg")
    assert subprocess.run(cmd, capture_output=True).returncode == 2
    print("Bundle byte-identical to archive. CSV/JSON/SVG reopened. Existing output rejected.")
    (top/"field.csv").write_text("station,position,depth,method,v02,v06,v08,vmean,note\nW,15,1,wall,,,,-1,edge\nA,12,2,0.2/0.8,-1,,1,,\nB,9,1,0.6,,1,,,\nE,6,1,wall,,,,-1,edge\n")
    meta = json.loads(manifest.read_text())
    meta.update(units="si", start_bank="right")
    (top/"field.json").write_text(json.dumps(meta))
    output = top/"balanced"
    custom = cli + [top/"field.json", top/"field.csv", "--out", output, "--units", "us"]
    subprocess.run(custom, check=True, capture_output=True)
    read = rows(output/"stations.csv")
    net = json.loads((output/"summary.json").read_text())["summary"]
    assert abs(net["net_flow"]) < 1e-12 and abs(net["gross_flow"]*0.3048**3-6)<1e-12
    assert [r["bank"] for r in read]==["right","","","left"]
    assert [round(float(r["flow"])*0.3048**3,4) for r in read]==[-1.5,0,3,-1.5]
    assert [r["station"] for r in read if "REVERSE" in r["flags"]]==["W","E"]
    assert "CANCELLATION" in net["notices"][0]
    print("Independent decreasing traverse, two walls, mixed point readings, cancellation and US conversion passed.")
    bad = (top/"field.csv").read_text().replace("0.2/0.8,-1,,1,,","0.2/0.8,-1,,,,")
    (top/"field.csv").write_text(bad)
    out = top/"rejected"
    invalid = subprocess.run(cli + [top/"field.json",top/"field.csv","--out",out],capture_output=True,text=True)
    assert invalid.returncode==2 and "line 3 station 'A': v08" in invalid.stderr and not out.exists()
    print(invalid.stderr.strip())
