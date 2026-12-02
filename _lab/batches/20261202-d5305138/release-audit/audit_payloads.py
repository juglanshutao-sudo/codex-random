#!/usr/bin/env python3
"""Inspect immutable payload bytes without materializing duplicate media trees."""
import datetime
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COMMIT = 'cb1977c644db69e08d3b51a6bfe82b93224fc299'

def blob(path):
    return subprocess.check_output(['git','show',f'{COMMIT}:{path}'],cwd=ROOT)

manifest = json.loads((HERE/'preflight-cb1977/source-manifests.json').read_text())
byproject = {p['project']:{f['path']:f for f in p['files']} for p in manifest}
result = {'auditor':'/root/release_audit','fixed_commit':COMMIT,
          'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'method':'read immutable Git objects, compare hashes, concatenate in memory; no raw checkpoint copies written',
          'checkpoint_pairs':[], 'recovered_p15':[], 'fresh_p15':[], 'media_headers':[]}
p16 = 'vorticity-triptych--d5305138--p16'
for rel in sorted(byproject[p16]):
    if not rel.startswith('outputs/v3/checkpoints/') or not rel.endswith('.parts.json'):
        continue
    record = json.loads(blob(p16+'/'+rel))
    parent = str(Path(rel).parent)
    pieces = []
    for part in record['parts']:
        raw = blob(p16+'/'+parent+'/'+part['file'])
        assert len(raw)==part['bytes']
        assert hashlib.sha256(raw).hexdigest()==part['sha256']
        pieces.append(raw)
    raw = b''.join(pieces)
    assert len(raw)==record['bytes'] and hashlib.sha256(raw).hexdigest()==record['sha256']
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        assert archive.testzip() is None
        members = [{'name':z.filename,'bytes':z.file_size,'crc32':f'{z.CRC:08x}'} for z in archive.infolist()]
    result['checkpoint_pairs'].append({'manifest':rel,'parts':len(pieces),'bytes':len(raw),
                                       'sha256':record['sha256'],'all_part_and_whole_hashes_match':True,
                                       'zip_members':members,'all_zip_crc_checks_pass':True})
p15 = 'interlock-forge--d5305138--p15'
rec = json.loads(blob(p15+'/evidence/v3/recovery2-artifacts.json'))
for row in rec['restored']:
    actual = byproject[p15][row['path']]
    assert actual['sha256'] == row['sha256'] and actual['bytes'] == row['bytes']
    result['recovered_p15'].append({'path':row['path'],'sha256':actual['sha256'],'matches_record':True})
for row in rec['fresh_rerenders']:
    actual = byproject[p15][row['path']]
    assert actual['sha256'] == row['sha256'] and actual['bytes'] == row['bytes']
    assert actual['sha256'] != row['previous_sha256']
    result['fresh_p15'].append({'path':row['path'],'sha256':actual['sha256'],
                               'previous_sha256':row['previous_sha256'],'is_fresh_not_byte_restoration':True})
media = [(p16,'outputs/v3/tidemarks-conservative.mp4'),(p16,'outputs/v3/transport-comparison.mp4'),
         (p16,'outputs/master/tidemarks.mp4'),('pinjoint-score--d5305138--p14','outputs/v3/performance/animation.mp4'),
         (p15,'evidence/v3/run/custom/media/assembly.mp4')]
for project, rel in media:
    path = ROOT/project/rel
    expected = byproject[project][rel]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected['sha256']
    command=['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]
    process=subprocess.run(command,capture_output=True,text=True,cwd=HERE,timeout=20)
    assert process.returncode == 0
    probe=json.loads(process.stdout)
    result['media_headers'].append({'path':project+'/'+rel,'source_sha256':expected['sha256'],
                                   'command':command,'exit_code':process.returncode,'ffprobe':probe,
                                   'scope':'container/stream metadata only; no playback or fresh full decode claimed'})
result['summary']={'pair_count':len(result['checkpoint_pairs']),
                   'part_count':sum(x['parts'] for x in result['checkpoint_pairs']),
                   'pair_bytes':sum(x['bytes'] for x in result['checkpoint_pairs']),
                   'old_p15_restored_hash_matches':len(result['recovered_p15']),
                   'fresh_p15_heroes_verified':len(result['fresh_p15']),
                   'actual_media_header_probes':len(result['media_headers'])}
result['completed_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
(HERE/'preflight-cb1977/payload-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result['summary'],indent=2))
