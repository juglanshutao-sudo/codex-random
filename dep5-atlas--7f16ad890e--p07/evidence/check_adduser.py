"""Read a pinned Debian source archive from stdin without extracting any files."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dep5atlas import audit, parse

expected = "484cdde2d48053be40657b564375469fc577e89f3b984b01aed247b6081355b8"
data = sys.stdin.buffer.read(334253)
if len(data) != 334252 or hashlib.sha256(data).hexdigest() != expected:
    sys.exit("Expected Debian adduser_3.152.tar.xz (334252 bytes, pinned SHA256).")
with tarfile.open(fileobj=io.BytesIO(data), mode="r:xz") as archive:
    files = sorted(m.name.split("/", 1)[1] for m in archive
                   if m.isfile() or m.issym() or m.islnk())
    copyright_data = archive.extractfile("adduser-3.152/debian/copyright").read()
report = audit(files, parse(copyright_data.decode("utf-8")))
print(json.dumps({
    "source": "Debian adduser 3.152",
    "tar_sha256": expected,
    "copyright_sha256": hashlib.sha256(copyright_data).hexdigest(),
    "source_paths": report["total"],
    "uncovered_paths": report["uncovered"],
    "files_stanzas": len(report["rules"]),
    "unmatched_stanzas": [r["id"] for r in report["rules"] if r["state"] == "unmatched"],
    "shadowed_stanzas": [r["id"] for r in report["rules"] if r["state"] == "shadowed"],
    "selected_chains": {
        r["path"]: [h["id"] for h in r["chain"]] for r in report["paths"]
        if r["path"] in ("adduser", "AdduserLogging.pm", "check_pot.sh", "po/fr.po")
    }
}, indent=2))
