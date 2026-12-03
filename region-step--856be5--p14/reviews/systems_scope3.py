"""V3 multi-target and optimized FIFO checks, /root/systems_panel."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as dd:
    m=Path(dd)/"model.scxml"
    def run(body,events=(),opts=()):
        m.write_text('<scxml xmlns="http://www.w3.org/2005/07/scxml" version="1.0">'+body+'</scxml>')
        r=subprocess.run([sys.executable,*opts,"-B",str(root/"region_step.py"),str(m),"--json",*events],capture_output=True,timeout=5)
        return r.returncode,json.loads(r.stdout)
    regions='<parallel id="P"><state id="left"><state id="l0"/><state id="l1"/></state><parallel id="right"><state id="audio"><state id="a0"/><state id="a1"/></state><state id="sub"><state id="s0"/><state id="s1"/></state></parallel></parallel>'
    prefix='<state id="start"><transition event="restore" target="TARGET"/></state>'
    for targets,expected in [("a1 l1",["l1","a1","s0"]),("s1 a1 l1",["l1","a1","s1"])]:
        rc,rep=run(prefix.replace("TARGET",targets)+regions,["--event","restore"])
        assert rc==0 and rep["leaves"]==expected
        row=rep["macros"][1]["steps"][0]
        print("nested orthogonal",targets,rep["leaves"],row["candidates"])
    for targets in ["l0 l1","right a1","s1 s1","not_found a1"]:
        rc,rep=run(prefix.replace("TARGET",targets)+regions)
        print("invalid targets",targets,rc,rep["error"])
        assert rc==2
    queue='<state id="open"><onentry><raise event="unhandled"/><raise event="good"/></onentry><transition event="good" target="done"/></state><final id="done"/>'
    a=run(queue);b=run(queue,opts=["-O"])
    assert a==b and a[1]["leaves"]==["done"]
    print("ignored internal followed by transition: optimized JSON identical",a[1]["leaves"])
