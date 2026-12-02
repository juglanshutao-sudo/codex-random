"""Run from anywhere with the candidate project directory as argv[1]."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from PIL import Image

project = Path(sys.argv[1]).resolve()
def app(*args):
    return subprocess.run([sys.executable,"-B",str(project/"ham_lantern.py"),*map(str,args)],
                          capture_output=True,text=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))
def digest(content):
    return hashlib.sha256(content).hexdigest()

with tempfile.TemporaryDirectory() as work:
    w = Path(work)
    original = project/"examples"/"harbor.iff"
    probe = app("inspect",original)
    size = json.loads(probe.stdout)
    dest = w/"harbor.png"
    exp = app("export",original,dest)
    trace = app("trace",original,82,40)
    assert [probe.returncode,exp.returncode,trace.returncode] == [0,0,0]
    witness = json.loads(trace.stdout)
    with Image.open(dest) as pic:
        pic.load()
        assert pic.size == (193,104) and pic.mode == "RGBA"
        rgba = pic.tobytes()
        rgb = pic.convert("RGB").tobytes()
        pixel = list(pic.getpixel((82,40)))
    external = subprocess.check_output(["ffmpeg","-v","error","-i",str(original),
                                       "-threads","1","-f","rawvideo","-pix_fmt","rgb24","-"])
    assert rgb == external and pixel == witness["rgba"] and size["rgba_sha256"] == digest(rgba)
    src = original.read_bytes()
    def code(bits):
        return sum(((src[b["data_offset"]]>>b["bit"])&1)<<b["plane"] for b in bits[:6])
    assert code(witness["plane_bits"]) == witness["code"]
    for k, name in enumerate("RGB"):
        point = witness["sources"][name]
        if "planes" in point:
            assert code(point["planes"]) == point["code"]
        expected = src[point["cmap_offset"]] if "cmap_offset" in point else (point["code"]%16)*17
        assert expected == pixel[k]
    print("independent RGB equality",len(rgb),digest(rgb),"pixel",pixel,
          "writers",[witness["sources"][c].get("x") for c in "RGB"])
    raw = (project/"evidence"/"raw.iff").read_bytes()
    offset = raw.index(b"BODY")
    pos = offset+8
    size = int.from_bytes(raw[offset+4:pos],"big")
    assert len(raw) == pos+size and size%2 == 0
    bad = bytearray(raw[:-2])
    bad[4:8] = struct.pack(">I",len(bad)-8)
    bad[offset+4:pos] = struct.pack(">I",size-2)
    damaged = w/"late.iff"
    damaged.write_bytes(bad)
    saved = dest.read_bytes()
    bt = app("trace",damaged,0,0)
    be = app("export",damaged,dest)
    assert bt.returncode == be.returncode == 2 and dest.read_bytes() == saved
    assert app("export",original,dest).returncode == 0 and dest.read_bytes() == saved
    print("late error and preserved old PNG",bt.returncode,be.returncode,be.stderr.strip(),"retry 0")
    control = app("inspect",project/"evidence"/"raw.iff")
    for active in [0,1]:
        extension = b"CRNG" + struct.pack(">IHHHBB",8,0,8192,active,0,1)
        b = raw[:offset]+extension+raw[offset:]
        path = w/f"cycle-{active}.iff"
        path.write_bytes(b[:4]+struct.pack(">I",len(b)-8)+b[8:])
        r = app("inspect",path)
        output = w/f"cycle-{active}.png"
        e = app("export",path,output)
        if r.returncode == 0:
            val = json.loads(r.stdout)
            static_hash = val["rgb_sha256"] == json.loads(control.stdout)["rgb_sha256"]
        else:
            static_hash = None
        print("CRNG active",active,"inspect/export/published",r.returncode,e.returncode,output.exists(),
              "same static RGB",static_hash)
        if active == 1:
            assert r.returncode == e.returncode == 2 and not output.exists(), "active CRNG accepted as ordinary static image"
