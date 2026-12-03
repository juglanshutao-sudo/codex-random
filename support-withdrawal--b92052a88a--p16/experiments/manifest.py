"""Capture unconditional dependency fields, or rebuild the sample from saved facts."""
import argparse
import json
import re
from importlib.metadata import distribution
from pathlib import Path


def capture():
    rows = []
    for name in ("httpx", "httpcore"):
        meta = distribution(name).metadata
        rows.append({"name": meta["Name"], "version": meta["Version"],
                     "license": meta.get("License-Expression") or meta.get("License"),
                     "Requires-Dist (unconditional)": [v for v in meta.get_all("Requires-Dist", [])
                                                        if ";" not in v]})
    return rows


def project(rows):
    rules = []
    for row in rows:
        parent = row["name"]
        for field in row["Requires-Dist (unconditional)"]:
            child = re.match(r"[\w.-]+", field).group(0)
            rules.append({"id": parent + "/" + child, "if": [parent], "then": child})
    return {"roots": ["httpx", "httpcore"], "rules": rules,
            "events": [["withdraw", "httpx"], ["withdraw", "httpcore"], ["add", "httpx"]]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-capture", type=Path)
    args = parser.parse_args()
    output = project(json.loads(args.from_capture.read_text())) if args.from_capture else capture()
    print(json.dumps(output, indent=2))
