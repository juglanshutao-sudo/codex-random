"""Retrieve pinned public survey examples or verify existing local copies."""
from pathlib import Path
import argparse
import hashlib
import json
from urllib.request import urlopen

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path, nargs="?", default=Path("raw"))
parser.add_argument("--check", action="store_true", help="verify existing files offline")
args = parser.parse_args()
sources = json.loads((Path(__file__).resolve().parents[1]/"examples/sources.json").read_text())
args.directory.mkdir(parents=True, exist_ok=True)
for name, source in sources.items():
    path = args.directory/name
    if path.exists() or args.check:
        data = path.read_bytes()
    else:
        with urlopen(source["url"], timeout=30) as remote:
            data = remote.read()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != source["bytes"] or digest != source["sha256"]:
        raise SystemExit(f"invalid size or SHA-256 for {name}")
    if not path.exists():
        with path.open("xb") as out:
            out.write(data)
    print(name, len(data), digest)
