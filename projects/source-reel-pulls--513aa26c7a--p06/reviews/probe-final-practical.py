"""Sender/receiver separated by deletion of temp sender; CLI has no media dependency."""
import csv
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw

def csv_rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))
def tc(f):
    return f"00:00:{f//24:02d}:{f%24:02d}"
def command(script,*args,code):
    p=subprocess.run([sys.executable,"-B",script,*args],capture_output=True,text=True)
    print(script,p.returncode,(p.stdout or p.stderr).strip())
    assert p.returncode==code
def picture(roll,i):
    im=Image.new("RGB",(80,48),"#234458" if roll=="A" else "#84290f")
    d=ImageDraw.Draw(im)
    d.text((4,3),f"{roll} {i:02d}",fill="white")
    d.ellipse((i*2+2,23,i*2+14,35),fill="white")
    return im.tobytes()
with TemporaryDirectory() as scratch:
    tmp=Path(scratch)
    sender=tmp/"sender"
    sender.mkdir()
    cuts=[(0,"A",8,12),(4,"B",8,10),(12,"A",10,14)]
    edl=sender/"cut.edl"
    edl.write_text("FCM: NON-DROP FRAME\n"+"".join(
        f"{n:03d} {roll} V C {tc(a)} {tc(b)} {tc(r)} {tc(r+b-a)}\n"
        for n,(r,roll,a,b) in enumerate(cuts,1)))
    inventory=sender/"rolls.csv"
    inventory.write_text("reel,start,end\n"+"".join(f"{roll},{tc(0)},{tc(24)}\n" for roll in "AB"))
    report=sender/"report"
    command("pull.py",edl,inventory,"--rate","24","--before","1","--after","2","--out",report,code=0)
    receiver=tmp/"receiver"
    shutil.copytree(report,receiver)
    frame_size=80*48*3
    for roll in "AB":
        (sender/roll).write_bytes(b"".join(picture(roll,f) for f in range(24)))
    for row in csv_rows(report/"pulls.csv"):
        media=(sender/row["reel"]).read_bytes()
        start,end=(int(row[k]) for k in ("in_frame","out_frame"))
        (receiver/row["pull_id"]).write_bytes(media[start*frame_size:end*frame_size])
    shutil.rmtree(sender)
    command("handoff.py",receiver,code=0)
    received={}
    for r in csv_rows(receiver/"recut.csv"):
        media=(receiver/r["pull_id"]).read_bytes()
        base=int(r["covered_rec_in_tc"].split(":")[-1])
        for delta,pos in enumerate(range(int(r["offset_in"]),int(r["offset_out"]))):
            assert base+delta not in received
            received[base+delta]=media[pos*frame_size:(pos+1)*frame_size]
    expected={t+i-a:picture(s,i) for t,s,a,b in cuts for i in range(a,b)}
    assert received==expected
    print("originals unavailable",not sender.exists(),"record frames",sorted(received),"hash",
          hashlib.sha256(b"".join(received[i] for i in sorted(received))).hexdigest())
    sheet=Image.new("RGB",(8*80,2*48),"black")
    for i,data in received.items():
        sheet.paste(Image.frombytes("RGB",(80,48),data),((i%8)*80,(i//8)*48))
    if len(sys.argv)>1: sheet.save(sys.argv[1])
    (receiver/"pulls.csv").unlink()
    command("handoff.py",receiver,code=2)
