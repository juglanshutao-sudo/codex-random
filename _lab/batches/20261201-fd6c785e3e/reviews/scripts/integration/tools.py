"""Check four published command lines with independent data. Run from the checkout."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path.cwd()
with TemporaryDirectory() as scratch:
    temp = Path(scratch)
    def run(slot, script, *args, expect=0):
        directory, = root.glob(f"*--fd6--p{slot:02d}")
        proc = subprocess.run([sys.executable, "-B", str(directory/script), *map(str,args)],
                              cwd=temp, capture_output=True, text=True)
        if proc.returncode != expect:
            raise RuntimeError((slot, args, proc.returncode, proc.stderr))
        return proc.stdout
    # RIdx with two logical PNG aliases sharing a physical header. Set the
    # second target to exactly one byte before the header, in the first chunk.
    def chunk(code, payload):
        return code + len(payload).to_bytes(4,"big") + payload + bytes(len(payload)%2)
    def u32(x): return x.to_bytes(4, "big")
    for offset, success in [(48,True),(47,False)]:
        idx = chunk(b"RIdx",u32(2)+b"Pict"+u32(1)+u32(48)+b"Pict"+u32(2)+u32(offset))
        blob = chunk(b"FORM", b"IFRS"+idx+chunk(b"PNG ", b"x"))
        src=temp/"package"; src.write_bytes(blob)
        data=json.loads(run(5,"atlas.py",src,"--lookup","Pict","2","--json",expect=0 if success else 1))
        assert data["lookup"]["status"] == ("resolved" if success else "invalid")
    print("P05 alias and offset boundary passed")
    ndx=temp/"beads.ndx"; ndx.write_text("[ A ]\n1 3 5\n[ B ]\n2 3 6\n")
    derived=temp/"missing.ndx"
    run(6,"beads.py","derive",ndx,"--total","7","--expr","~(A | B)","--out",derived)
    assert derived.read_text().splitlines()[1].split()==["4","7"]
    run(6,"beads.py","inspect",derived,"--total",7)
    print("P06 union complement reopens as IDs 4 and 7")
    src=temp/"sample.vtt"; out=temp/"target.vtt"; anchors=temp/"anchors.csv"
    src.write_text("WEBVTT\n\ncue1\n00:01.000 --> 00:04.000 align:start\nA<00:02.000>B\n")
    anchors.write_text("source_ms,target_ms\n0,100\n2000,3100\n4000,4100\n")
    run(7,"retime.py","apply",src,anchors,out)
    assert "00:01.600 --> 00:04.100 align:start\nA<00:03.100>B" in out.read_text()
    print("P07 unequal slopes preserve settings and inline boundary")
    shelf=temp/"shelf.csv"; plan=temp/"plan.json"
    shelf.write_text("barcode,call_number\n09,QA1 .H5\n02,QA1 .H49\n08,QA1 .H501\n")
    plan.write_text(run(8,"shelf.py","plan",shelf,"--json"))
    repaired=run(8,"shelf.py","replay",shelf,plan).splitlines()
    assert [row.split(",")[0] for row in repaired[1:]]==["02","09","08"]
    print("P08 Cutter decimal ordering and zero-prefixed barcodes round trip")
