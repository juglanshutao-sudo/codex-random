"""End-to-end checks through the public CLI, including independent manual fixtures."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, succeeds=True):
    process = subprocess.run([sys.executable, ROOT/"quilt.py", *map(str,args)], text=True, capture_output=True)
    assert (process.returncode == 0) == succeeds, (process.args,process.stdout,process.stderr)
    return process.stdout if succeeds else process.stderr


def data(path):
    return json.loads(path.read_text())


def inspect_chunks(path):
    # Independent of quilt.py and Pillow's APNG parser.
    raw = path.read_bytes()
    assert raw[:8] == bytes.fromhex("89504e470d0a1a0a")
    cursor, sequence, delays = 8, 0, []
    while cursor < len(raw):
        length = int.from_bytes(raw[cursor:cursor+4],"big")
        kind = raw[cursor+4:cursor+8]
        body = raw[cursor+8:cursor+8+length]
        checksum = raw[cursor+8+length:cursor+12+length]
        assert zlib.crc32(kind+body) == int.from_bytes(checksum,"big")
        if kind in (b"fcTL",b"fdAT"):
            assert int.from_bytes(body[:4],"big") == sequence
            sequence += 1
        if kind == b"fcTL":
            ms,den,dispose,blend = struct.unpack(">HHBB",body[-6:])
            assert (den,dispose,blend) == (1000,0,0)
            delays.append(ms)
        cursor += length+12
    assert cursor == len(raw)
    return delays


def test_fixture(tmp):
    # Same RGBA bytes in 2×1 and 1×2 tiles. Hidden RGB differs across
    # translated duplicates. Final transparent frame has nonzero hidden RGB.
    a,b = (21,67,143,1),(254,151,32,101)
    hidden = (251,6,223,0)
    frames = [
        {(1,2):a,(2,2):b,(5,0):hidden},
        {(1,2):a,(2,2):b,(5,0):hidden},
        {(4,4):a,(5,4):b,(0,0):hidden},
        {(5,3):a,(5,4):b}, {(4,0):hidden},
    ]
    delays = [41,62,89,13,65535]
    paths = []
    for i, points in enumerate(frames):
        im = Image.new("RGBA",(6,5))
        for xy,rgba in points.items():
            im.putpixel(xy,rgba)
        paths.append(tmp/f"input-{i}.png")
        im.save(paths[-1])
    src, atlas, restored = tmp/"src", tmp/"atlas", tmp/"unpacked"
    cli("new",src,*paths)
    p = data(src/"quilt.json")
    for row,ms in zip(p["frames"],delays):
        row["ms"] = ms
    (src/"quilt.json").write_text(json.dumps(p))
    cli("build",src/"quilt.json",atlas,"--max-side",8)
    meta = data(atlas/"atlas.json")
    assert [r["tile"] for r in meta["frames"]] == [0,0,0,1,None]
    assert [r["offset"] for r in meta["frames"]] == [[1,2],[1,2],[4,4],[5,3],[0,0]]
    assert [r[2:] for r in meta["tiles"]] == [[2,1],[1,2]]
    assert inspect_chunks(atlas/"preview.png") == delays
    cli("check",atlas,"--source",src/"quilt.json")
    # An artist accidentally exporting onto a source directory cannot overwrite it.
    assert "exists" in cli("build",src/"quilt.json",src,succeeds=False)
    src.rename(tmp/"source-offline")
    cli("restore",atlas,restored)
    rp = data(restored/"quilt.json")
    assert [(r["name"],r["ms"]) for r in rp["frames"]] == [(r["name"],r["ms"]) for r in p["frames"]]
    for path,row in zip(paths,rp["frames"]):
        original,actual = Image.open(path), Image.open(restored/row["file"])
        assert actual.size == original.size and actual.tobytes() == original.tobytes()
    # Edit the artist's returned source files, then consume that project again.
    changed = restored/rp["frames"][2]["file"]
    im = Image.open(changed).convert("RGBA")
    im.putpixel((0,1),(108,154,231,255))
    im.save(changed)
    rp["frames"][2]["ms"] = 107
    (restored/"quilt.json").write_text(json.dumps(rp))
    revised = tmp/"revised"
    cli("build",restored/"quilt.json",revised)
    cli("check",revised,"--source",restored/"quilt.json")
    assert inspect_chunks(revised/"preview.png")[2] == 107
    assert len(data(revised/"atlas.json")["tiles"]) == 3
    # A changed reference coordinate is detectable even if it stays in bounds.
    meta["frames"][0]["offset"] = [2,2]
    (atlas/"atlas.json").write_text(json.dumps(meta))
    assert "checksum mismatch" in cli("restore",atlas,tmp/"corrupt",succeeds=False)
    assert not (tmp/"corrupt").exists()
    return dict(input_frames=5, unique_tiles=2, revised_unique_tiles=3, exact_delays=delays,
                hidden_rgb_roundtrip=True, corrupt_offset_rejected=True, edit_ms=107)


def test_moth(tmp):
    src = ROOT/"example/moth"
    bundle = tmp/"moth"
    cli("build",src/"quilt.json",bundle)
    cli("check",bundle,"--source",src/"quilt.json")
    for filename in ("atlas.json","preview.png","atlas.png"):
        assert (bundle/filename).read_bytes() == (ROOT/"example/compiled"/filename).read_bytes(), filename
    meta = data(bundle/"atlas.json")
    delays = [r["ms"] for r in meta["frames"]]
    assert inspect_chunks(bundle/"preview.png") == delays
    w,h = meta["sheet"]
    grid_area = 48*32*8
    assert w*h < grid_area
    result = dict(source_grid_pixels=grid_area, atlas_pixels=w*h, area_reduction_percent=round(100*(1-w*h/grid_area),2),
                  duration_ms=sum(delays), atlas_json_bytes=(bundle/"atlas.json").stat().st_size,
                  atlas_png_bytes=(bundle/"atlas.png").stat().st_size, frames=len(delays), tiles=len(meta["tiles"]))
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        raw = subprocess.check_output([ffprobe,"-v","error","-show_entries","frame=pts_time","-of","json",bundle/"preview.png"])
        pts = [round(float(r["pts_time"])*1000) for r in json.loads(raw)["frames"]]
        assert pts == [sum(delays[:i]) for i in range(len(delays))]
        result["ffprobe_start_ms"] = pts
    return result


def test_empty(tmp):
    im = Image.new("RGBA",(3,4))
    path = tmp/"empty.png"
    im.save(path)
    src = tmp/"blank"
    dest = tmp/"blank-output"
    cli("new",src,path,"--ms",1)
    cli("build",src/"quilt.json",dest,"--max-side",1)
    meta = data(dest/"atlas.json")
    assert meta["sheet"] == [1,1] and meta["tiles"] == []
    cli("check",dest,"--source",src/"quilt.json")
    return "one-frame APNG, 1 ms, 1 × 1 empty atlas"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        print(json.dumps(dict(moth=test_moth(tmp), adversarial=test_fixture(tmp), all_empty=test_empty(tmp)),indent=2,ensure_ascii=False))
