"""Verify received fingerprints against the independent HTTP fixtures and clean retries."""
import hashlib
import json
from pathlib import Path
import sys

root, evidence = map(Path, sys.argv[1:3])
sha=lambda data:hashlib.sha256(data).hexdigest()

def load(file):
    return json.loads((evidence/file).read_text())

output=[]
for mode, subdir in [('truncated','short-fixed'),('same-size','same-size')]:
    for event in load(subdir+'/short-export.json')['playback']:
        original=(root/event['source']).read_bytes()
        sent=original[:30000] if mode=='truncated' else original.replace(b'Lavf',b'Kavf',1)
        assert event['source_sha256']==sha(original)
        assert event['received_sha256']==sha(sent)!=sha(original)
        assert event['failure_reason']=='hash_mismatch' and not event['source_verified'] and event['status']=='failed'
        assert event['playback_seq'] is None and event['position_seconds']==0
        output.append([mode,event['source'],event['failure_reason'],event['playback_seq']])
for order in ['ab','ba']:
    rows=load('final-chromium/'+order+'-after.json')['playback']
    assert rows[0]['received_sha256']==sha(b'TECH_ONLY intentionally invalid media') and not rows[0]['source_verified']
    for row in rows[1:]:
        assert row['source_verified'] and row['received_sha256']==row['source_sha256']==sha((root/row['source']).read_bytes())
    output.append([order, '4 verified successful starts', [(r['track'],r['playback_seq']) for r in rows]])
print(json.dumps(output,indent=2))
