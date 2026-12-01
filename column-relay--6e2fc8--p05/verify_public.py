"""Compare the CLI export against independently counted source fields."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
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
print(json.dumps({"revision": fixture["revision"], "article": fixture["article"], "match": True,
                  "regions": len(actual), "pages": sorted({p["file_id"] for p in actual}),
                  "lines": sum(p["lines"] for p in actual), "tokens": sum(p["tokens"] for p in actual)}, indent=2))
