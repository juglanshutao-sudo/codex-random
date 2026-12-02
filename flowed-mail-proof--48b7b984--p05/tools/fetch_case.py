"""Fetch the public, immutable-by-digest Bugzilla attachment into a new file."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

URL = "https://bugzilla.mozilla.org/rest/bug/attachment/9441605"
SHA256 = "ab360a7d195c97ed77ae5d2c2c2dbd212bbab257901dd8614e35342df818ac9e"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("output", type=Path)
args = cli.parse_args()
with urlopen(URL, timeout=30) as response:
    item = json.load(response)["attachments"]["9441605"]
data = base64.b64decode(item["data"], validate=True)
if len(data) != 817 or hashlib.sha256(data).hexdigest() != SHA256:
    cli.exit(1, "upstream attachment differs from the measured bytes\n")
with args.output.open("xb") as f:
    f.write(data)
print(f"{len(data)} bytes {SHA256} {args.output}")
