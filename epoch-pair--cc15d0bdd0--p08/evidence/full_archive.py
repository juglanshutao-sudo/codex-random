"""Replay the public Vallado verification archive without vendoring the full dataset."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
data = Path(sys.argv[1]).read_bytes()
blob = sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
if blob != '59b0cd847f0beee56aca8cdfd8835772b2892aae':
    raise SystemExit('Input differs from the frozen public verification archive')
rows = data.splitlines()
profile = b'\n'.join(row[:69] if row.startswith((b'1 ', b'2 ')) else row for row in rows) + b'\n'
with TemporaryDirectory(dir=ROOT / 'evidence') as temp:
    directory = Path(temp)
    source = directory / 'archive.tle'
    source.write_bytes(profile)
    cmd = [sys.executable,'-B',str(ROOT/'epoch_pair.py'),'--as-of','2056-12-31T23:59:59Z']
    report = json.loads(subprocess.check_output([*cmd,str(source)]))
    export = subprocess.run([*cmd,str(source),'--format','tle'],capture_output=True,check=True)
    snapshot = directory / 'selected.tle'
    snapshot.write_bytes(export.stdout)
    reopened = json.loads(subprocess.check_output([*cmd,str(snapshot)]))
    print(json.dumps(dict(upstream_blob=blob, raw_sha256=sha256(data).hexdigest(),
          normalized_sha256=report['sources'][0]['sha256'], physical_lines=len(rows),
          decided=Counter(row['status'] for row in report['pairs']),
          diagnostics=[{'lines':item['lines'],'code':item['code']} for item in report['rejected']],
          reopened_objects=reopened['selected'], reopened_rejections=len(reopened['rejected']),
          selected_sha256=sha256(export.stdout).hexdigest()),indent=2))
