"""Inspect a known GDAL test archive and all extracted tiles with independent readers."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).resolve()
digest = hashlib.sha256(source.read_bytes()).hexdigest()
assert digest == "303e07453592b1977370b1e1b6be6ec3c754ea0a5bb0035cd751587b6b8ba40d", digest
print("source sha256", digest, flush=True)
print(subprocess.check_output(["gdalinfo", "--version"], text=True).strip(), flush=True)
with tempfile.TemporaryDirectory() as temp:
    out = Path(temp) / "extracted"
    result = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "tilepier.py"),
                             "extract", source, out, "-z", "0", "-z", "1", "--require-complete"],
                            check=True, capture_output=True, text=True)
    print("\n".join(result.stdout.splitlines()[:-1]))
    rows = [json.loads(l) for l in (out / "present.jsonl").read_text().splitlines()]
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as db:
        for r in rows:
            blob, = db.execute("SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?",
                               (r["z"], r["x"], (1 << r["z"]) - 1 - r["y"])).fetchone()
            file = out / r["path"]
            assert blob == file.read_bytes()
            info = json.loads(subprocess.check_output(["gdalinfo", "-json", "-checksum", str(file)]))
            assert info["size"] == [256, 256] and info["driverShortName"] == "JPEG"
            print(r["path"], "byte-identical, RGB band checksums", [b["checksum"] for b in info["bands"]])
    assert len(rows) == 5
