"""Offline release checks, including independent lift and SVG reconstruction."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from worksheet_check import check_worksheet
from probe import run
from warp import build, DEFAULT, NS

ROOT=Path(__file__).resolve().parent
def cli(*args,ok=True):
    result=subprocess.run([sys.executable,str(ROOT/'warp.py'),*args],capture_output=True,text=True)
    assert (result.returncode==0)==ok,(args,result.stderr)
    return result

def verify():
    result=run()
    plain=build(dict(DEFAULT,phrase='ABCD',tieup=[[1,3],[2,4],[],[]],treadling=[1,2]))
    assert plain['drawdown']==[[1,0,1,0],[0,1,0,1]]
    assert all(f['length']==1 for f in plain['floats'])
    twill=build(dict(DEFAULT,phrase='ABCD',treadling=[1,2,3,4]))
    assert twill['drawdown']==[[1,1,0,0],[0,1,1,0],[0,0,1,1],[1,0,0,1]]
    assert all(f['length']==2 for f in twill['floats'])
    floating=build(dict(DEFAULT,phrase='AB',tieup=[[1,2,3,4],[],[],[]],treadling=[1]))
    assert {f['face'] for f in floating['floats'] if f['yarn']=='warp'}=={'front'}
    assert {f['face'] for f in floating['floats'] if f['yarn']=='weft'}=={'back'}
    assert all(f['length'] is None for f in floating['floats'])
    n=worksheet_cells=witnesses=bundles=0
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for src in sorted((ROOT/'examples').glob('*.json')):
            out=tmp/src.stem
            cli('build',src,out)
            restored=tmp/(src.stem+'-reopened')
            cli('reopen',out/'plate.svg',restored)
            for f in out.iterdir():
                assert f.read_bytes()==(restored/f.name).read_bytes()==(src.with_suffix('')/f.name).read_bytes()
            s=json.loads(src.read_text())
            d=json.loads((out/'draft.json').read_text())
            rects=ET.parse(out/'plate.svg').findall(f'.//{{{NS}}}pattern/{{{NS}}}rect')
            observed={(int(r.get('x')),int(r.get('y'))):r.get('fill') for r in rects}
            expected={(x,len(s['treadling'])-p-1):(s['warp'] if shaft in s['tieup'][t-1] else s['weft'])
                      for x,shaft in enumerate(d['threading']) for p,t in enumerate(s['treadling'])}
            assert observed==expected and len(rects)==len(expected)
            count, found=check_worksheet(out/"loom.svg",s,d)
            worksheet_cells+=count
            witnesses+=found
            bundles+=1
            n+=len(rects)
        cli('name','A',tmp/'single')
        cli('name','B',tmp/'single',ok=False)
        cli('name','?',tmp/'empty',ok=False)
        for key,value in [('groups',['AA','B','C','D']),('repeats',True),('treadling',[0]),('tieup',[[1,1],[],[],[]]),('phrase','安'),('warp','red')]:
            try:build(dict(DEFAULT,phrase='A')|{key:value})
            except ValueError:pass
            else:raise AssertionError(key)
    return dict(**result,oracles=['plain','2/2 twill','unbound'],svg_cells=n,byte_identical_reopened_bundles=bundles,worksheet_cells=worksheet_cells,printed_periodic_witnesses=witnesses)

if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
