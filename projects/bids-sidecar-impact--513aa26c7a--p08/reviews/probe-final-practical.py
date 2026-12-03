"""Run with PyBIDS installed; materialize both trees, independently read effective metadata."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from bids import BIDSLayout, __version__

def put(file, v):
    file.parent.mkdir(exist_ok=True, parents=True)
    file.write_text(json.dumps(v))
with TemporaryDirectory() as scratch:
    tmp=Path(scratch)
    raw=tmp/"original"
    put(raw/"dataset_description.json", {"Name":"Original","BIDSVersion":"1.11.2","DatasetType":"raw"})
    put(raw/"bold.json", {"RepetitionTime":1.5,"EchoTime":0.03})
    before="sub-01/sub-01_task-rest_bold.json"
    after="sub-02/sub-02_task-rest_bold.json"
    put(raw/before,{"RepetitionTime":3.0,"FlipAngle":45})
    proposal=tmp/"proposal.json"
    put(proposal,{"RepetitionTime":2.2,"FlipAngle":55})
    scans=[]
    for sub, task in [("01","rest"),("02","rest"),("03","rest"),("02","movie")]:
        file=Path(f"sub-{sub}/func/sub-{sub}_task-{task}_bold.nii.gz")
        (raw/file).parent.mkdir(parents=True,exist_ok=True)
        (raw/file).touch()
        scans.append(file)
    actual=tmp/"physical"
    shutil.copytree(raw,actual)
    (actual/before).unlink()
    shutil.copyfile(proposal,actual/after)
    trees=[BIDSLayout(str(r),validate=False) for r in (raw,actual)]
    def invoke(dest,code,suffix):
        output=tmp/suffix
        cmd=[sys.executable,"-B","impact.py",str(raw),before,str(proposal),"--move-to",dest,"--out",str(output)]
        p=subprocess.run(cmd,capture_output=True,text=True)
        print("preview",dest,"exit",p.returncode)
        assert p.returncode==code
        if code==2:
            print(p.stderr.replace(str(tmp),"<tmp>").strip())
            assert not output.exists()
            return
        doc=json.loads((output/"impact.json").read_text())
        with (output/"impact.csv").open() as f:
            csv_rows=list(csv.DictReader(f))
            assert {x["scan"] for x in csv_rows}=={s.as_posix() for s in scans}
        return doc
    doc=invoke(after,0,"ok")
    for row in doc["scans"]:
        f=row["scan"]
        pair=[layout.get_metadata(str(r/f)) for r,layout in zip((raw,actual),trees)]
        for n,key in enumerate(("before","after")):
            act={k["key"]:k[key][-1]["value"] for k in row["keys"] if k[key]}
            assert act==dict(pair[n]),(act,pair[n])
        print("PyBIDS",__version__,f,row["outcome"],pair)
    assert doc["counts"]=={"value_changed":2,"out_of_scope":2}
    assert not (raw/after).exists() and (raw/before).exists()
    # Occupied destination and an otherwise valid move to the root that creates a tie.
    invoke("bold.json",2,"occupied")
    tie=invoke("task-rest_bold.json",1,"tie")
    assert sum(r.get("conflict_transition")=="introduced" for r in tie["scans"])==3
    print("introduced conflicts",3,"original source retained",(raw/before).exists())
