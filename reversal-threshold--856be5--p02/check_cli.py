"""Exercise invalid inputs, the missing reversal example and byte-for-byte replay."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

with TemporaryDirectory() as root:
    root = Path(root)
    for args in [["--step","0"],["--guess","0.8"],["--fit-slope","nan"],["--low","8","--high","4"]]:
        p=subprocess.run([sys.executable,"lab.py","trace","--out",str(root/"bad")]+args,capture_output=True,text=True)
        assert p.returncode==2 and not (root/"bad").exists()
        print(args,p.returncode,p.stderr.splitlines()[-1])
    for folder in ("one","two"):
        cmd=[sys.executable,"lab.py","trace","--no-plot","--threshold","1","--step",".5",
             "--seed","20261477","--out",str(root/folder)]
        subprocess.run(cmd,check=True,capture_output=True)
    for file in ("trials.csv","profile.csv","result.json"):
        assert (root/"one"/file).read_bytes()==(root/"two"/file).read_bytes()
    import json
    r=json.loads((root/"one"/"result.json").read_text())
    assert r["reversals"]==2 and r["reversal_est"] is None
    print("seed 20261477: 2 turns, reversal estimate null, likelihood",r["mle_est"])
    print("repeat invocation: trials.csv, profile.csv and result.json byte identical")
