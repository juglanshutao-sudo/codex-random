"""Reproduce a labeled 7-shard handoff, missing-part rejection, and late-range collection."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def run(*arguments, rc=0):
    done = subprocess.run([sys.executable,"-B",str(HERE/"atlas.py"),*map(str,arguments)],
                          capture_output=True,text=True)
    if done.returncode != rc:
        raise RuntimeError(done.stderr or done.stdout)
    return done.stdout.strip() if rc == 0 else done.stderr.strip()


with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    labels=root/"labels.json"
    # Use stable accession labels for each position.
    labels.write_text(json.dumps([f"herbarium-{j:03}" for j in range(9)]))
    paths=[root/f"p{i}.sqlite" for i in range(7)]
    for i, path in enumerate(paths):
        run("init",9,3,7,i,path,"--universe",labels)
        run("step",path,20)
    print("Complete full plan:",run("verify",*reversed(paths),"--universe",labels))
    print("Missing submission:",run("verify",*paths[:-1],rc=2))
    dest=root/"late.jsonl"
    print("Verified late subrange:",run("gather",dest,*paths[4:],"--part-range",4,7))
    actual=[json.loads(line) for line in dest.read_text().splitlines()]
    oracle=list(itertools.combinations(range(9),3))
    assert [(int(r["rank"]),tuple(r["items"])) for r in actual] == list(enumerate(oracle))[48:84]
    print("All 36 JSONL rows agree with independent itertools oracle, from rank 48 through 83.")
