"""Reopen a V1 archive and compare it to one corrected, fully recomputed V2 card."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import json

root=Path(__file__).resolve().parents[1]
with TemporaryDirectory() as temp:
    directory=Path(temp)
    original=(root/"samples/cards.csv").read_text()
    revised=original.replace("Table1,9,returned,1,6,1","Table1,9,returned,1,5,2",1)
    assert revised!=original
    cards=directory/"cards.csv";cards.write_text(revised)
    packet=directory/"new.zip"
    cmd=[sys.executable,"-B",str(root/"stableford.py")]
    subprocess.run(cmd+["build",str(root/"samples/course.csv"),str(cards),str(packet)],check=True,stdout=subprocess.DEVNULL)
    output=subprocess.check_output(cmd+["compare",str(root/"demo/return.zip"),str(packet)])
    r=json.loads(output);assert len(r["holes"])==1 and r["holes"][0]["hole"]==1
    assert r["summary"][0]["changes"]["return_points"]=={"before":35,"after":36},r["summary"]
    sys.stdout.buffer.write(output)
