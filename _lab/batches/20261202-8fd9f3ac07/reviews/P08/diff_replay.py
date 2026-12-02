"""Run from P08 checkout. Uses a separate image reader and source-free archived proofs."""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageChops

def cmd(*args):
    return subprocess.run([sys.executable,'-B','glyph_ration.py',*args],capture_output=True)

with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    a,b=d/'a.json',d/'b.json'
    for input_path,text,proof in [(d/'old','ffff猫\n f',a),(d/'new','fff\nff ',b)]:
        input_path.write_text(text)
        assert cmd('check','tests/offset.bdf',input_path,'--size','13x12','--x','-1','--baseline','4','--step','6','--out',proof).returncode==0
        assert cmd('show',proof,'--pbm',proof.with_suffix('.pbm')).returncode==0
        input_path.unlink()
    before,after=[Image.open(q.with_suffix('.pbm')).convert('1') for q in (a,b)]
    reference=ImageChops.logical_xor(before,after)
    out=d/'xor.pbm'
    v=cmd('diff',a,b,'--pbm',out)
    assert v.returncode==0 and Image.open(out).size==reference.size
    # PBM black marks a pixel that changed. A Pillow XOR produces white there.
    assert Image.open(out).convert('1').tobytes()==ImageChops.invert(reference).tobytes()
    count=sum(bool(s) for s in reference.convert("L").tobytes())
    bbox=reference.getbbox()
    print('13x12 diff',count,bbox,v.stdout.decode().splitlines()[0])
    assert str(list(bbox)) in v.stdout.decode() and str(count)+' px' in v.stdout.decode()
    assert cmd('diff',b,a,'--strict','--pbm',out).returncode==3
    saved=out.read_bytes()
    q=json.loads(a.read_bytes())
    q['covered']+=1
    # Recalculate the integrity digest to exercise independent structural checks.
    q.pop('proof_sha256')
    canon=json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    q['proof_sha256']=hashlib.sha256(canon.encode()).hexdigest()
    a.write_text(json.dumps(q))
    assert cmd('diff',a,b,'--pbm',out).returncode==2 and out.read_bytes()==saved
    assert cmd('show','evidence/panel.json','--pbm',d/'legacy.pbm').returncode==0
    assert (d/'legacy.pbm').read_bytes()==Path('evidence/panel.pbm').read_bytes()
    print('reverse strict 3; rehashed malformed metadata 2 + preserved output; V1 legacy bytes identical')
