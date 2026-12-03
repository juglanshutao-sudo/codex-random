"""Rebuild exact and canonical groups without importing the program's marker/inspection functions."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from collections import defaultdict
import json,unicodedata
root=Path(__file__).resolve().parents[2]
def get(file,style,values):
    p=run(['node',root/'counter.mjs',file,style,values,'--audit'],capture_output=True,text=True,check=True);return json.loads(p.stdout)
def check(a,exact,repeat,canonical):
    assert [(g['values'],g['positions']) for g in a['collisions']]==exact
    assert [(g['value'],g['positions']) for g in a['repeatedRequests']]==repeat
    assert [[g['values'] for g in anchor['variants']] for anchor in a['canonicalGroups']]==canonical
    for g in a['canonicalGroups']:
        assert len({x['marker'] for x in g['variants']})==len(g['variants'])
        assert {unicodedata.normalize('NFC',x['marker']) for x in g['variants']}=={g['nfc']}
    print('Exact',exact,'repeat',repeat,'NFC values',canonical)
station=root/'examples/press.json'; accents=root/'examples/accents.json'
check(get(station,'cs-station','1,5,5,9'),[([1,5,9],[1,2,3,4])],[(5,[2,3])],[])
check(get(station,'cs-station','5,5'),[],[(5,[1,2])],[])
check(get(accents,'cs-accent','1,2,3,2,4..7'),[([1,3],[1,3])],[(2,[2,4])],[[[1,3],[2]]])
with TemporaryDirectory() as wd:
    f=Path(wd)/'ring.json'
    f.write_text(json.dumps({'cs-ring':{'system':'fixed','symbols':['Å','A\u030a','Å','Ⓐ','A','Å'],'suffix':') '}}))
    check(get(f,'cs-ring','1..6'),[([3,6],[3,6])],[],[[[1],[2],[3,6]]])
print('Compatibility-only circled A and plain A stay separate.')
