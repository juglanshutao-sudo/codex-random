"""Compare the CLI export against independently counted source fields."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from relay import Issue
from public_sample import EDITION, collate

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
parser.add_argument("--fetch", action="store_true", help="fetch pinned public files absent from folder")
args = parser.parse_args()
fixture = collate(args.folder, args.fetch)
report = Issue(args.folder / (EDITION + "-METS.xml")).extract(fixture["article"])
actual = [{"file_id": p["file_id"], "region": p["region"], "lines": len(p["lines"]),
           "tokens": sum(l["tokens"] for l in p["lines"]), "bbox": list(map(int, p["bbox"]))}
          for group in report["segments"] for p in group["parts"]]
if actual != fixture["regions"] or not report["complete"]:
    raise SystemExit("Extraction differs from direct XML collation")
# Independent oracle on the source tokens, without reusing the renderer.
expected_joins = []
for item in fixture["regions"]:
    fname = f"{EDITION}-000{item['file_id'][-1]}.xml"
    alto = ET.parse(args.folder / "ALTO" / fname)
    block = alto.find(f'.//TextBlock[@ID="{item["region"]}"]')
    lines = block.findall("TextLine")
    for left, right in zip(lines, lines[1:]):
        a = left.findall("String")[-1]
        b = right.findall("String")[0]
        if (a.get("SUBS_TYPE") == "HypPart1" and b.get("SUBS_TYPE") == "HypPart2"
                and a.get("SUBS_CONTENT") == b.get("SUBS_CONTENT")):
            expected_joins.append((a.get("ID"), b.get("ID"), a.get("SUBS_CONTENT")))
observed = [(j["from"]["string_id"], j["to"]["string_id"], j["word"])
            for group in report["segments"] for j in group["joins"]]
if observed != expected_joins or len(observed) != 42:
    raise SystemExit("Reading-text substitutions differ from direct token collation")
print(json.dumps({"revision": fixture["revision"], "article": fixture["article"], "match": True, "verified_hyphen_pairs": len(observed),
                  "regions": len(actual), "pages": sorted({p["file_id"] for p in actual}),
                  "lines": sum(p["lines"] for p in actual), "tokens": sum(p["tokens"] for p in actual)}, indent=2))
