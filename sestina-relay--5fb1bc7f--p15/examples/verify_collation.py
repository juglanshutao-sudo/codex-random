"""Run the public CLI against the same editorial pause, edit it and reopen the result."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=False)
def run(file,*args):
    return subprocess.run([sys.executable,str(root/file),*map(str,args)],check=True,
                          text=True,capture_output=True).stdout
def cli(*args):
    return run('relay.py',*args)
session = out/'session.json'
print(run('examples/collation_case.py',session))
def extract(path,focus):
    sig = hashlib.sha256(path.read_bytes()).digest()
    report = json.loads(cli('collate',path,focus,'--format','json'))
    assert hashlib.sha256(path.read_bytes()).digest() == sig
    return report

before = extract(session,'word.A')
broken = [r['field'] for r in before['rows'] if r['status']=='待修']
assert broken == ['II.2','IV.5','VI.6']
paper = out/'word-a.html'
paper.write_text(cli('collate',session,'word.A','--format','html'), encoding='utf-8')
print(f'Before repairing: 1 collate call, {len(before["rows"])} associated loci, '
      f'{len(broken)} failures, {sum(len(r["versions"]) for r in before["rows"])} readings.')
print('Affected by the accepted plan:',[r['field'] for r in before['rows'] if r['versions'][-1]['links']])
print('Historical routes:',[r['field'] for r in before['rows'] if r['status']=='仅异稿关联'])
profile = extract(session,'envoi.profile')
assert len(profile['rows'])==3
print('Envoi comparison:',[(r['field'],r['versions'][-1]['links']) for r in profile['rows']])
accepted = json.loads((root/'examples/edition/baseline.json').read_text(encoding='utf-8'))['fields']
for k in broken:
    print(cli('resolve',session,k,'--editor','Kit Vale','--text',accepted[k]).strip())
after = extract(session,'word.A')
assert not any(r['status']=='待修' for r in after['rows'])
print('After repairing: 0 failures, three revised lines credited to Kit Vale.')
for k in broken:
    row=next(r for r in after['rows'] if r['field']==k)
    assert row['versions'][-1]['credits']==['Kit Vale']
    assert row['versions'][-1]['decision']['mode']=='edit'
    assert row['versions'][1]['value'].lower().rstrip('.,').endswith('horn')
print(cli('publish',session,out/'edition').strip())
second=out/'edition/session.json'
assert extract(second,'word.A')==after
print(cli('publish',second,out/'reopened').strip())
for f in (out/'edition').iterdir():
    assert f.read_bytes()==(out/'reopened'/f.name).read_bytes()
print('Reopened: identical collation including credits, and five byte-identical edition files.')
