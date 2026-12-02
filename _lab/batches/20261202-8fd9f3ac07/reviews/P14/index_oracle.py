"""Run in the product folder. Independently decode all BWTSHF1 bytes and suffix rows."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, sys, struct, hashlib, json, zlib, statistics, time

def run(*args):
    p=subprocess.run([sys.executable,'-B','shelf.py',*args],capture_output=True)
    assert p.returncode==0,p.stderr
    return json.loads(p.stdout)

with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    src,idx=folder/'source',folder/'index'
    # Independent legal corpus digest, full byte alphabet, and repeated adjacent NULs.
    legal=Path('/usr/share/common-licenses/GPL-2').read_bytes()[600:2648]
    data=bytes(range(256))+legal+b'\x00\x00\xff\x00'*128+'书架📚书架'.encode()
    src.write_bytes(data)
    run('build',src,idx,'--rank-stride','17','--sample-stride','23')
    src.unlink()
    stats=run('inspect',idx)
    record=idx.read_bytes()
    assert hashlib.sha256(record[:-32]).digest()==record[-32:]
    magic,n,k,s,primary,a=struct.unpack('<8s5I',record[:28])
    assert magic==b'BWTSHF1\0' and n==len(data) and a==256
    payload=zlib.decompress(record[28:-32])
    order=sorted(range(n+1),key=lambda i:data[i:])
    inv={pos:r for r,pos in enumerate(order)}
    last=payload[:n+1]
    assert primary==inv[0] and last==bytes(data[i-1] if i else 0 for i in order)
    counters=[0]*256
    pos=n+1
    for r in range(n+2):
        if r%k==0:
            assert struct.unpack_from('<256I',payload,pos)==tuple(counters)
            pos+=1024
        if r<n+1 and r!=primary:
            counters[last[r]]+=1
    expected=[inv[i] for i in range(0,n+1,s)]
    assert payload[pos:]==struct.pack(f'<{len(expected)}I',*expected)
    for pattern in [b'',b'\x00',b'\x00\x00',b'\xff\x00',b'license',b'\xad\x9f','书架'.encode(),data[400:447]]:
        actual=run('locate',idx,'--hex',pattern.hex())
        expected=[i for i in range(n+1) if data.startswith(pattern,i)]
        assert actual['offsets']==expected and actual['count']==len(expected)
    print('rows/checkpoints/samples',n+1,stats['checkpoints'],stats['suffix_samples'],'all independently decoded, 8 CLI queries')
    print('source SHA-256',hashlib.sha256(data).hexdigest(),'index bytes',len(record))
    # Public Python API is deliberately timed after one validated open.
    sys.path.insert(0,str(Path.cwd()))
    from fmindex import FMIndex
    warm=FMIndex.load(idx)
    p=b'license'
    times=[]
    for _ in range(9):
        start=time.perf_counter()
        run('count',idx,'license')
        times.append(time.perf_counter()-start)
    start=time.perf_counter()
    for _ in range(20000):
        warm.count(p)
    elapsed=time.perf_counter()-start
    print('cold CLI median ms',round(statistics.median(times)*1000,3),'warm count us',round(elapsed*1e6/20000,3))
