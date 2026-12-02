"""Independent CLI cases added after fixes. Pass a git archive containing P05-P08."""
import csv
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile

archive=Path(sys.argv[1]).resolve()
def call(directory,cmd,*args,code=0,**kw):
    proc=subprocess.run([sys.executable,'-B',cmd,*map(str,args)],cwd=directory,capture_output=True,timeout=30,**kw)
    assert proc.returncode==code,(proc.args,proc.returncode,proc.stderr,proc.stdout)
    return json.loads(proc.stdout)

def chunk(kind,data):
    return kind+struct.pack('>I',len(data))+data+b'\0'*(len(data)%2)
def test_p05(d):
    root=next(archive.glob('*--p05'))
    dat=b'archive member\r\n'+bytes(range(255))
    contents=b'IFRS'+chunk(b'RIdx',struct.pack('>I4sII',1,b'Data',27091,36))+chunk(b'BINA',dat)
    path=d/'archive.blorb';path.write_bytes(chunk(b'FORM',contents))
    out=d/'data.bin'
    result=call(root,'atlas.py',path,'--lookup','Data',27091,'--json','--export',out)['export']
    assert out.read_bytes()==dat and result['sha256']==hashlib.sha256(dat).hexdigest()
    assert (result['start'],result['end'],result['bytes'])==(44,44+len(dat),len(dat))
    print('P05 handmade binary sidecar range and checksum',result['start'],result['end'],len(dat),result['sha256'])
def test_p06(d):
    if 'GMX' not in os.environ:
        return
    root=next(archive.glob('*--p06'))
    ndx=d/'beads.ndx';ndx.write_text('[ load ]\n7 8 6 5 3\n[ black ]\n7 6 1\n')
    out=d/'Kept.ndx'
    r=call(root,'beads.py','derive',ndx,'--gro','examples/beads.gro','--expr','load - black',
           '--name','Kept','--out',out,'--verify-with-gmx',os.environ['GMX'])
    assert out.read_bytes()==b'[ Kept ]\n3 5 8\n' and r['export']['native_verification']['ordered_ids_verified']==3
    print('P06 fresh native difference',out.read_text().splitlines(),r['export']['sha256'])
def test_p07(d):
    root=next(archive.glob('*--p07'));v=d/'radio.vtt'
    v.write_text('WEBVTT\n\n00:00.000 --> 00:03.000\nRadio\n')
    cuts=d/'cuts.csv';cuts.write_text('source_ms,target_ms\n0,0\n1000,1200\n3000,3200\n')
    obs=d/'observations.csv';obs.write_text('source_ms,observed_ms,label\n1250,1454,door\n525,628,bell\n2122,2325,whistle\n')
    new=d/'replaced.vtt';new.write_bytes(b'old');new.chmod(0o640)
    extra=['--replace','--observations',obs,'--max-error-ms']
    for cap,rc in [(3,3),(4,0)]:
        r=call(root,'retime.py','apply',v,cuts,new,*extra,cap,'--json',code=rc)['observations']
        assert [x['residual_ms'] for x in r['rows']]==[-4,2,-3]
        assert (r['median_absolute_ms'],r['max_absolute_ms'],r['over_tolerance'])==(3,4,1 if rc==3 else 0)
        assert (new.read_bytes()==b'old')==(rc==3) and new.stat().st_mode & 0o777==0o640
    print('P07 independent signed residuals [-4,+2,-3], median abs=3, max=4; limits 3/4 -> exits 3/0, mode 0640')
def test_p08(d):
    root=next(archive.glob('*--p08'))
    plan=call(root,'shelf.py','plan','examples/cart.csv','--json')
    target=plan['target'];path=d/'plan.json';path.write_text(json.dumps(plan))
    rng=random.Random(8858)
    for run in range(20):
        arr=target.copy()
        rng.shuffle(arr)
        if run%2:
            arr[rng.randrange(len(arr))]='EXTRA100'
        expected=[x for x in arr if x in target]
        ranks=[target.index(x) for x in expected]
        longest=max(len(s) for n in range(len(ranks)+1) for s in itertools.combinations(ranks,n) if list(s)==sorted(s))
        residue=len(expected)-longest
        payload=('barcode\n'+'\n'.join(arr)+'\n').encode()
        r=call(root,'shelf.py','rescan',path,'-','--json',input=payload,code=int(arr!=target))
        assert r['minimum_common_relocations']==residue
        if len(expected)<len(arr):
            assert r['status']=='inventory_mismatch' and r['moves'] is None
        else:
            assert len(r['moves'])==residue
            for move in r['moves']:
                code,before=move['barcode'],move['before']
                arr.remove(code);arr.insert(arr.index(before) if before else len(arr),code)
            assert arr==target
    for example,rc in [('incomplete',1),('pending',1),('confirmed',0)]:
        r=call(root,'shelf.py','rescan','evidence/catalog-plan.json',f'examples/rescan-{example}.csv','--json',code=rc)
        if example=='incomplete':
            assert r==json.loads((root/'evidence/rescan-mismatch.json').read_text())
        print('P08',example,r['status'],'minimum matched lifts',r['minimum_common_relocations'])
    print('P08 20 seeded physical rescans vs exhaustive retained subsequences and list simulation')
with tempfile.TemporaryDirectory() as temp:
    workspace=Path(temp)
    for test in [test_p05,test_p06,test_p07,test_p08]:
        test(workspace)
