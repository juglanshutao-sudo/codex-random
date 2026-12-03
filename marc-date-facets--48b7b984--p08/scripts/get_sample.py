"""Reconstruct the exact third-party sample; do not redistribute the full file."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

manifest = json.loads((Path(__file__).resolve().parents[1] / 'examples/upstream.json').read_text())
with urlopen(manifest['url'], timeout=30) as response:
    data = response.read()
if len(data) != manifest['bytes'] or hashlib.sha256(data).hexdigest() != manifest['sha256']:
    sys.exit('source verification failed')
with Path(sys.argv[1]).open('xb') as out:
    out.write(data)
print(manifest['sha256'])
