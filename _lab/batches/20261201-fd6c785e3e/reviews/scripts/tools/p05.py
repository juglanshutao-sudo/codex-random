"""Independent full CLI receipt, reconstruct the media and challenge a missing boot entry."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
def run(args, code=None, **opts):
    p = subprocess.run(args, cwd=root, capture_output=True, timeout=15, **opts)
    if code is not None:
        assert p.returncode == code, (args, p.returncode, p.stderr)
    return p

def cli(path, *args, code=0):
    p = run([sys.executable, 'atlas.py', path, *args, '--json'], code)
    return p.returncode, json.loads(p.stdout)

def digest(data):
    return hashlib.sha256(data).hexdigest()

src = root / 'examples/tide-bell.zblorb'
broken = root / 'examples/misbound.zblorb'
data = src.read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    run([sys.executable, 'examples/build.py', '--out', d], 0)
    for f in (src, broken):
        assert f.read_bytes() == (d / f.name).read_bytes()
    _, report = cli(src)
    # Parse directly using the IFF byte representation, then compare each receipt coordinate.
    off = 12
    inventory = []
    while off + 8 <= len(data):
        ident, size = struct.unpack_from('>4sI', data, off)
        inventory.append((off, ident.decode('ascii'), size))
        off += 8 + size + (size % 2)
    assert off == len(data) == report['form_end'] == 8 + int.from_bytes(data[4:8], 'big')
    assert inventory == [(c['header'], c['kind'], c['size']) for c in report['chunks']]
    entries = list(struct.iter_unpack('>4sII', data[24:24 + 12*int.from_bytes(data[20:24],'big')]))
    assert [(u.decode(), n, t) for u,n,t in entries] == [(r['usage'],r['number'],r['target']) for r in report['resources']]
    for u,n,t in entries:
        row = cli(src,'--lookup',u.decode().strip(),str(n))[1]['lookup']['rows'][0]
        assert row['target'] == t and data[t:t+4].decode() == row['chunk']['kind']
    cover = report['cover']['target']
    assert data[cover+8:cover+16] == b'\x89PNG\r\n\x1a\n'
    assert struct.unpack('>II',data[cover+24:cover+32]) == (48,48)
    audio = next(t for u,n,t in entries if u==b'Snd ')
    length = 8 + int.from_bytes(data[audio+4:audio+8], 'big')
    aiff=d/'bell.aiff'; aiff.write_bytes(data[audio:audio+length])
    media = json.loads(run(['ffprobe','-v','error','-show_entries','stream=codec_name,sample_rate,channels,duration','-of','json',aiff],0).stdout)['streams'][0]
    assert media['sample_rate']=='8000' and media['channels']==1
    print('complete good package',digest(data),'chunks',inventory,'index',entries,'AIFF',media)
    failure=cli(broken,'--lookup','Snd','3',code=1)[1]
    assert failure['lookup']['rows'][0]['region']=='payload' and failure['issues'][0]['offset']==80
    assert cli(src,'--lookup','Pict','123',code=3)[1]['lookup']['status']=='missing'
    # A resource sidecar is usable without any Exec entries at all.
    empty = d/'sidecar.blorb'
    empty.write_bytes(b'FORM'+struct.pack('>I',16)+b'IFRSRIdx'+struct.pack('>II',4,0))
    assert not cli(empty)[1]['issues']
    defect=d/'missingboot.zblorb'
    altered=bytearray(data); altered[28:32] = struct.pack('>I',1);defect.write_bytes(altered)
    rc,res=cli(defect,'--lookup','Exec','1',code=None)
    print('single nonzero Exec exit/status/diagnostics',rc,res['lookup']['status'],res['issues'])
    tool=os.environ.get('BLORBTOOL')
    if tool:
        for command,file in [('list','blorbtool-list.txt'),('index','blorbtool-index.txt')]:
            got=run([sys.executable,tool,'examples/tide-bell.zblorb',command],0).stdout
            assert got==(root/'evidence'/file).read_bytes(),(command,got)
        print('upstream list/index byte match',digest(Path(tool).read_bytes()))
    interpreter=os.environ.get('DFROTZ')
    if interpreter:
        for key,ending in [(b's\n',b'three boats turn toward the light'),(b'w\n',b'one lamp fades into the mist')]:
            p=run([interpreter,'-p','examples/tide-bell.zblorb'],0,input=key)
            assert ending in p.stdout
        print('interpreter both endings confirmed')
    assert digest(data)==digest(src.read_bytes())
