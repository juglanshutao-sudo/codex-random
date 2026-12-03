"""Verify the exact local hashes of third-party data against the retrieval manifest."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / 'evidence/sources.json').read_text())
failed = False
for item in manifest['files']:
    path = root / item['path']
    if not path.is_file() or sha256(path.read_bytes()).hexdigest() != item['sha256']:
        print(f'Digest mismatch: {path}',file=sys.stderr)
        failed = True
if failed:
    sys.exit(1)
print(f"Verified {len(manifest['files'])} local files against the {manifest['retrieved_on']} retrieval manifest.")
