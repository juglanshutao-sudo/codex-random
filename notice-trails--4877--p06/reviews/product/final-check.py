"""Replay audits using only the fixed snapshots and their actual positions."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from subprocess import run
import sys,json
root=Path(__file__).resolve().parents[2]
sources=list((root/'examples/snapshots').glob('*.json')); bib=root/'examples/bibliography.txt'
def cli(*args,code=0):
    p=run([sys.executable,'-B',root/'notice_trails.py',*args],capture_output=True,text=True)
    assert p.returncode==code,(p.stdout,p.stderr)
    return p.stdout
report=json.loads(cli('audit',bib,*sources,'--format','json'))
count=0
for e in report['links']:
    t=json.loads(cli('trace',e['id'],bib,*reversed(sources)))
    assert t['notice']==e['notice'] and t['affected_work']==e['affected_work']
    for w in t['source_assertions']:
        src=root/'examples/snapshots'/w['snapshot'];assert sha256(src.read_bytes()).hexdigest()==w['sha256']; v=json.loads(src.read_bytes())
        for k in w['pointer'].strip('/').split('/'):v=v[int(k)] if isinstance(v,list) else v[k]
        assert w['assertion']==v;count+=1
assert (len(report['citations']),len(report['links']),count)==(6,3,8)
cli('trace','L999',bib,*sources,code=2)
print('Real bibliography:',len(report['citations']),'DOIs,',len(report['links']),'links,',count,'raw assertions exactly recovered. L999 exits 2.')
with TemporaryDirectory() as tmp:
    d=Path(tmp); f=d/'work.json'; b=d/'bib.txt'; o=d/'report.json'
    base=json.loads((root/'examples/snapshots/retraction-notice.json').read_bytes())
    w=base['message']['update-to'][0];base['message']['update-to']=[w]; b.write_text(base['message']['DOI'])
    for label,parts,iso,conflict,invalid,dates in [
       ('same day',[[2023,4,22]],'2023-04-22T00:00:00Z',False,False,['2023-04-22']),
       ('compatible precision',[[2023]],'2023-04-22T00:00:00Z',False,False,None),
       ('contradiction',[[2023,4,22]],'2024-06-30T00:00:00Z',True,False,['2023-04-22','2024-06-30']),
       ('invalid leap day',[[2023,2,30]],'2023-04-22T00:00:00Z',False,True,['2023-04-22']),
       ('oversized year',[[4294967296,4,22]],'2023-04-22T00:00:00Z',False,True,['2023-04-22'])]:
        w['updated']['date-parts']=parts;w['updated']['date-time']=iso;f.write_text(json.dumps(base))
        text=cli('audit',b,f,'--format','json');r=json.loads(text); edge=r['links'][0]
        assert ('conflicting date representations within witness' in edge['review'])==conflict
        assert ('invalid date representation in witness' in edge['review'])==invalid
        assert dates is None or edge['dates']==dates
        assert not invalid or r['snapshot_issues'][0]['pointer'].endswith('/updated/date-parts')
        o.write_text(text);cli('verify',o,b,f)
        tr=json.loads(cli('trace','L1',b,f)); assert tr['source_assertions'][0]['assertion']==w
        print(label,edge['dates'],'conflict',conflict,'invalid',invalid,'verified')
