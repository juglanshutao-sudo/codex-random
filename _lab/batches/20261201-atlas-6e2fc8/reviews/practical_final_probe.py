"""Run independent final P05–P08 probes, with the 1814-04-02 issue directory as argument."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def project(slot):
    return next(ROOT.glob(f"*--6e2fc8--p{slot:02d}"))


def run(slot, script, args, expected=0):
    result = subprocess.run([sys.executable, "-B", script, *map(str, args)], cwd=project(slot),
                            capture_output=True, text=True)
    assert result.returncode == expected, (result.returncode, result.stdout, result.stderr)
    return result


def read(path):
    return json.loads(path.read_text())


def newspaper(issue, temp):
    out = temp / "article"
    mets = issue / "18140402_1-METS.xml"
    run(5, "relay.py", ["extract", mets, "DIVL28", "--out", out])
    article = read(out / "article.json")
    wanted_blocks = ["P3_TB00002", "P3_TB00003", "P3_TB00004", "P3_TB00005",
                     "P4_TB00001", "P4_TB00002"]
    assert [p["region"] for s in article["segments"] for p in s["parts"]] == wanted_blocks
    expected, total = [], 0
    for block in wanted_blocks:
        page = int(block[1])
        page_path = issue / "ALTO" / f"18140402_1-{page:04d}.xml"
        node = ET.parse(page_path).find(f".//TextBlock[@ID='{block}']")
        lines = node.findall("TextLine")
        total += len(lines)
        for left, right in zip(lines, lines[1:]):
            a = left.findall("String")[-1]
            b = right.findall("String")[0]
            if (a.get("SUBS_TYPE") == "HypPart1" and b.get("SUBS_TYPE") == "HypPart2"
                    and a.get("SUBS_CONTENT") == b.get("SUBS_CONTENT")):
                expected.append((a.get("ID"), b.get("ID"), a.get("SUBS_CONTENT")))
    actual = [(j["from"]["string_id"], j["to"]["string_id"], j["word"])
              for s in article["segments"] for j in s["joins"]]
    assert actual == expected
    assert sum(len(p["lines"]) for s in article["segments"] for p in s["parts"]) == total
    print(f"P05 DIVL28: {len(wanted_blocks)} source regions in order, {total} lines, {len(actual)} exact join triples")


def annotation(temp):
    fixture = project(6) / "examples/jetty.eaf"
    doc = ET.parse(fixture)
    header = doc.find("HEADER")
    values = ["整理甲", "整理乙"]
    for value in values:
        ET.SubElement(header, "PROPERTY", NAME="catalog-note").text = value
    source = temp / "local.eaf"
    doc.write(source, encoding="utf-8", xml_declaration=True)
    cut = {"id": "one", "source": source.name, "in": 1050, "out": 1300, "at": 17, "tiers": ["gloss"]}
    empty = {**cut, "id": "two", "in": 5000, "out": 5100, "at": 300}
    manifest = temp / "cut.json"
    manifest.write_text(json.dumps({"segments": [cut, empty]}))
    out = temp / "splice"
    run(6, "splice.py", [manifest, out])
    result = read(out / "mapping.json")
    first, later = result["segments"]
    assert first["included_tiers"] == ["speech", "word", "gloss"]
    assert (first["annotation_count"], later["annotation_count"], later["warnings"]) == (3, 0, ["empty-clip"])
    for segment in (first, later):
        assert segment["source_header"]["properties"] == [{"name":"catalog-note","value":v} for v in values]
        assert segment["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    by_tier = {a["tier"]: a for a in result["annotations"]}
    assert {k:v["source_id"] for k,v in by_tier.items()} == {"speech":"a3","word":"a7","gloss":"a8"}
    assert all(a["output_ms"] == [17,267] for a in by_tier.values())
    doc_out = ET.parse(out / "merged.eaf")
    assert doc_out.find(".//TIER[@TIER_ID='gloss']//REF_ANNOTATION").get("ANNOTATION_REF") == by_tier["word"]["output_id"]
    print("P06: 3 annotations at [17,267], two-level ancestry, duplicate property order preserved in both clips, empty-clip recorded")


def gradient(temp):
    out = temp / "gradient"
    base = ["examples/tidal-ink.ggr", out]
    run(7, "ramp_porter.py", base, 2)
    assert not out.exists()
    run(7, "ramp_porter.py", [*base, "--fg", "#ff0000", "--bg", "#00ff00"])
    with (out / "stops.csv").open() as f:
        rows = list(csv.DictReader(f))
    def rgba(row):
        return tuple(float(row[key]) for key in ("red","green","blue","alpha"))
    assert rgba(rows[0]) == (1,0,0,0) and rgba(rows[-1]) == (0,1,0,0)
    hard_edge = [rgba(r) for r in rows if float(r["offset"]) == 0.52]
    assert hard_edge == [(0,1,0,1), (1,0,0,1)]
    audit = read(out / "audit.json")
    assert hashlib.sha256((out / "gradient.svg").read_bytes()).hexdigest() == audit["svg_sha256"]
    print(f"P07: {len(rows)} stops; exact 0.52 discontinuity green to red; alternate transparent endpoints; missing context rejected")


def catalog(temp):
    folder = project(8)
    with (folder / "examples/pier-core.csv").open() as f:
        rows = list(csv.DictReader(f))
    external = temp / "core.csv"
    with external.open("w", newline="") as f:
        cols = ["Description", "OriginatorReference", "FileName"]
        writer = csv.DictWriter(f, cols, extrasaction="ignore")
        writer.writeheader()
        for row in reversed(rows):
            if row["OriginatorReference"] == "REEL-003":
                row["Description"] = ""
            writer.writerow(row)
    args = ["audit", "examples/pier.csv", "examples/pier/deposit", "--core", external]
    result = json.loads(run(8, "ledger.py", args, 1).stdout)
    assert result["core_catalog"]["checked_columns"] == ["Description"]
    assert result["finding_counts"] == {"verified":4, "core_disagrees":1}
    changed = next(a for a in result["assets"] if a["reference"] == "REEL-003")
    assert changed["core"]["differences"] == {"Description": {"expected":"", "observed":"Mooring line"}}
    assert not changed["differences"]
    print("P08: reversed external rows joined by ID, 4 verified, 1 blank authority description disagreed, WAV metadata unchanged")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        temp = Path(work)
        newspaper(Path(sys.argv[1]).resolve(), temp)
        annotation(temp)
        gradient(temp)
        catalog(temp)
