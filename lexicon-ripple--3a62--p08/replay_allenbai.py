"""Verify the two historical Bai datasets and the committed audit extract."""
import argparse
import csv
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from ripple import compare
from wordlist import AuditError, Snapshot, digest

ROOT = Path(__file__).resolve().parent
COMMITS = {"before": "17c0e3d64995713a702d65041663fa498f806a89",
           "after": "7fa023362c5d561b134ecfdb1ca90d2ad91024a2"}


def verify(root, fetch):
    expected = json.loads((ROOT / "evidence/allenbai.json").read_text())
    snapshots = []
    for side, rev in COMMITS.items():
        info = expected[side]
        checks = {t["resource"]: t["sha256"] for t in info["tables"].values()}
        checks[info["metadata"]] = info["metadata_sha256"]
        for name, expected_hash in checks.items():
            path = root / rev / name
            if fetch and not path.exists():
                url = f"https://raw.githubusercontent.com/lexibank/allenbai/{rev}/cldf/{name}"
                with urlopen(url, timeout=30) as response:
                    data = response.read()
                if hashlib.sha256(data).hexdigest() != expected_hash:
                    raise AuditError(f"download SHA-256 mismatch for {url}")
                path.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
                    f.write(data)
                os.replace(f.name, path)
            if not path.exists():
                raise AuditError(f"missing {path}; use --fetch or supply the pinned checkout")
            if digest(path) != expected_hash:
                raise AuditError(f"SHA-256 mismatch for {path}")
        snapshots.append(Snapshot(root / rev / info["metadata"]))
    result = compare(*snapshots)
    extract = {k: result[k] for k in ("before", "after", "summary", "mappings", "cells")}
    extract["affected_form_ids"] = [i["id"] for i in result["forms"]]
    if extract != expected:
        raise AuditError("computed evidence differs from evidence/allenbai.json")
    # Reference rows in this CSV were read directly from the pinned files by ID.
    trace_rows = []
    for form in result["forms"]:
        for side in ("before", "after"):
            src = form[side]
            language, = src["parent_rows"]["language"]
            parameter, = src["parent_rows"]["concept"]
            trace_rows.append([form["id"], side, str(src["line"]), language["id"], str(language["line"]),
                               language["ids"][0], parameter["id"], str(parameter["line"]),
                               parameter["ids"][0], form["disposition"]])
    with (ROOT / "evidence/allenbai-traces.csv").open(newline="") as f:
        reader = csv.reader(f)
        next(reader)
        if list(reader) != trace_rows:
            raise AuditError("form or parent locators differ from the pinned trace evidence")
    print(json.dumps(result["summary"]))
    print(f"Verified 8 input hashes and {len(trace_rows)} before/after form traces.", file=sys.stderr)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache",type=Path,help="directory containing one directory per pinned commit")
    p.add_argument("--fetch",action="store_true",help="download missing historical input files")
    args = p.parse_args()
    try:
        verify(args.cache,args.fetch)
    except (OSError,ValueError) as e:
        print(f"replay: {e}",file=sys.stderr)
        sys.exit(2)
