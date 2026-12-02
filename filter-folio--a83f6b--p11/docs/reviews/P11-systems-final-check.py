"""Run with the pinned P11 project directory as argument."""
from pathlib import Path
import csv, json, math, shutil, subprocess,sys,tempfile
from PIL import Image
project=Path(sys.argv[1]).resolve()
def run(*args,rc=0):
    r=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=project,text=True,capture_output=True)
    print(*args,r.returncode,(r.stderr or r.stdout).strip()); assert r.returncode==rc and 'Traceback' not in r.stderr
def lin(code):
    s=code/255
    return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4
rows_true=[[.50,.25,.25],[.0625,.8125,.125]]
black=[4,10]; scales=[640,128]
with tempfile.TemporaryDirectory() as d:
    base=Path(d);chart=base/'charts';run('folio.py','chart',chart)
    with (chart/'readings.csv').open() as handle: rows=list(csv.DictReader(handle))
    for item in rows:
        rgb=tuple(int(item[c]) for c in 'RGB')
        image=Image.open(chart/(item['patch']+'.png'))
        assert image.size==(640,360) and image.getpixel((240,100))==rgb and image.getpixel((399,259))==rgb and image.getpixel((400,260))==(0,0,0)
        for j,col in enumerate(('red_reading','cyan_reading')):
            signal=sum(a*lin(c) for a,c in zip(rows_true[j],rgb))
            item[col]=black[j]+scales[j]*(signal+(.009 if item['patch']=='warm' and j==0 else 0))
    def write():
        with (base/'filled.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader();w.writerows(rows)
    write()
    p=base/'portable';diagnostic='calibration.json';src=base/'src'
    shutil.copytree(project/'examples/window',src)
    cfg=json.loads((src/'folio.json').read_text());cfg['rgb_high']=[203,227,249];(src/'folio.json').write_text(json.dumps(cfg))
    def calibrate(dest,rc=0):
        run('folio.py','calibrate',src,base/'filled.csv',dest,'--kind','simulated','--source','independent reviewer simulator','--tolerance','.01',rc=rc)
    calibrate(p)
    cfg=json.loads((p/'folio.json').read_text())
    assert cfg['matrix']==rows_true and cfg['rgb_high']==[203,227,249]
    assert (base/'filled.csv').read_bytes()==(p/'readings.csv').read_bytes()
    rep=json.loads((p/diagnostic).read_text())
    assert rep['status']=='accepted' and len(rep['held_out'])==4
    for ent in rep['held_out']:
        for j,n in enumerate(('red','cyan')):
            expected=-.009 if ent['patch']=='warm' and j==0 else 0
            assert abs(ent['views'][n]['residual']-expected)<1e-12
    print('Recovered two exact matrix rows; held-out signed residuals matched eight independent expectations.')
    pp=base/'relocated';p.rename(pp);run('folio.py','render',pp,base/'proof');run('verify.py',pp,base/'proof')
    next(r for r in rows if r['patch']=='cool')['cyan_reading']+=scales[1]*.05
    write(); rejected=base/'rejected';calibrate(rejected,2)
    report=json.loads((rejected/diagnostic).read_text())
    assert report['failed_checks']==['cool/cyan'] and not (rejected/'folio.json').exists()
    assert abs(next(e for e in report['held_out'] if e['patch']=='cool')['views']['cyan']['residual']+.05)<1e-12
    print('Failed custom cool/cyan held-out control only, raw data retained:',(base/'filled.csv').read_bytes()==(rejected/'readings.csv').read_bytes())
    (pp/'readings.csv').write_text('altered archival raw input');(pp/'calibration.json').unlink()
    run('verify.py',pp,base/'proof');print('Verification scope probe: verifies derived project/proof after changes to archival calibration evidence.')
