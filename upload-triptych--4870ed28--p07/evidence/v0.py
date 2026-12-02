"""Fixed-input baseline: one SHA256 comparison on the counterexample."""
from pathlib import Path
import hashlib

examples = Path(__file__).resolve().parents[1] / "examples"
manifest = (examples / "conflict.changes").read_text()
expected, size, name = manifest.split("Checksums-Sha256:\n", 1)[1].splitlines()[0].split()
data = (examples / "clean" / "paper-folio_1.0-1_all.deb").read_bytes()
print(f"{name} SHA256 + size match: {hashlib.sha256(data).hexdigest() == expected and len(data) == int(size)}")
