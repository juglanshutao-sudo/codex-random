"""Measure available GIMP stock presets; takes a directory of GGR files."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ramp_porter import export


def sweep(root):
    rows = []
    with tempfile.TemporaryDirectory() as directory:
        for path in sorted(root.glob("*.ggr")):
            row = {"file":path.name, "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
            try:
                result = export(path,Path(directory)/path.stem,1,4096)
                row.update(stops=result["stop_count"], max_sampled_codes=result["audit"]["max_error_codes"])
            except ValueError as exc:
                row["error"] = str(exc)
            rows.append(row)
    if not rows:
        raise ValueError("no .ggr presets found")
    return {"count":len(rows), "converted":sum("stops" in r for r in rows), "presets":rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    args = parser.parse_args()
    print(json.dumps(sweep(args.directory),indent=2))
