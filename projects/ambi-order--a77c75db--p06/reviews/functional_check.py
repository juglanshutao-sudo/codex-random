"""Run from anywhere with the candidate project directory as argv[1]."""
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import wave

project = Path(sys.argv[1]).resolve()
def app(*args):
    return subprocess.run([sys.executable,"-B",str(project / "ambi_order.py"),*map(str,args)],
                          capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

def read(path):
    with wave.open(str(path)) as sound:
        shape = (sound.getnchannels(),sound.getsampwidth(),sound.getframerate(),sound.getnframes())
        data = sound.readframes(sound.getnframes())
    n = shape[1]
    vals = [int.from_bytes(data[i:i+n],"little",signed=True) for i in range(0,len(data),n)]
    return shape, data, list(zip(*[iter(vals)]*4))

def wave16(path, frames):
    with wave.open(str(path), "wb") as sound:
        sound.setparams((4,2,48000,0,"NONE","not compressed"))
        sound.writeframes(b"".join(struct.pack("<4h",*a) for a in frames))

with tempfile.TemporaryDirectory() as work:
    w = Path(work)
    source = project/"examples"/"linecheck-fuma.wav"
    dest = w/"converted.wav"
    scanned = app("scan", source,"--from","fuma")
    converted = app("convert",source,dest,"--from","fuma","--to","ambix")
    audited = app("audit",source,dest,"--from","fuma")
    assert [scanned.returncode,converted.returncode,audited.returncode] == [0]*3
    params, pcm, frames = read(source)
    outparams, outpcm, out = read(dest)
    assert params == outparams == (4,3,12000,36000)
    gain = Decimal(2).sqrt()
    mismatch = sum(x != (round(Decimal(W)*gain),Y,Z,X) for x,(W,X,Y,Z) in zip(out,frames))
    assert mismatch == 0
    digest = hashlib.sha256(outpcm).hexdigest()
    c = json.loads(converted.stdout)
    assert digest == c["output_pcm_sha256"] == json.loads(scanned.stdout)["output_pcm_sha256"]
    assert json.loads(audited.stdout)["mismatched_samples"] == 0
    print("normal", params, "scalar differences", mismatch, "PCM", digest)
    ret = w/"returned.wav"
    assert app("convert",dest,ret,"--from","ambix").returncode == 0
    assert read(ret)[1] == pcm
    target = w/"clip.wav"
    saturated = w/"saturated.wav"
    wave16(target,[(0,1,2,3),(32767,10,20,30),(-32768,4,5,6)])
    reject = app("convert",target,saturated,"--from","fuma")
    assert reject.returncode == 2 and not saturated.exists()
    accept = app("convert",target,saturated,"--from","fuma","--clip","saturate")
    assert accept.returncode == 0
    saved = saturated.read_bytes()
    assert read(saturated)[2] == [(0,2,3,1),(32767,20,30,10),(-32768,5,6,4)]
    again = app("convert",target,saturated,"--from","fuma","--clip","saturate")
    assert again.returncode == 2 and saturated.read_bytes() == saved
    broken = bytearray(saved)
    broken[-2] ^= 1
    corrupt = w/"wrong.wav"
    corrupt.write_bytes(broken)
    auditbad = app("audit",target,corrupt,"--from","fuma")
    assert auditbad.returncode == 1
    print("roundtrip equal; clipping",reject.returncode,json.loads(accept.stdout)["clipped_w_samples"],
          "occupied",again.returncode,"tamper",auditbad.returncode,json.loads(auditbad.stdout)["first_mismatch"])
    bad = w/"data-first.wav"
    sample = target.read_bytes()
    assert sample[12:16] == b"fmt " and sample[36:40] == b"data"
    ancillary = b"JUNK"+struct.pack("<I",1)+b"x"+bytes(1)
    for pos in [12,36]:
        candidate = sample[:pos]+ancillary+sample[pos:]
        ancillary_file = w/f"ancillary-{pos}.wav"
        ancillary_file.write_bytes(candidate[:4]+struct.pack("<I",len(candidate)-8)+candidate[8:])
        assert app("scan",ancillary_file,"--from","fuma").returncode == 0
    print("padded JUNK before fmt and before data: both accepted")
    bad.write_bytes(sample[:12]+sample[36:]+sample[12:36])
    try:
        read(bad)
    except wave.Error as exc:
        print("wave rejects reversed chunks",str(exc))
    else:
        raise AssertionError("bad fixture")
    br = app("scan",bad,"--from","fuma")
    outpath = w/"bad-output.wav"
    bc = app("convert",bad,outpath,"--from","fuma","--clip","saturate")
    print("misordered fmt/data scan,convert,published",br.returncode,bc.returncode,outpath.exists())
    assert (br.returncode,bc.returncode,outpath.exists()) == (2,2,False), "RIFF/WAVE fmt ordering"
