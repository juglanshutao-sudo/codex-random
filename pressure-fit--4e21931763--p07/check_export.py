"""Regression for the V1 stale CSV and transaction failure / retry cases."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
sys.dont_write_bytecode = True
from export_files import publish

base = Path(__file__).resolve().parent
def cli(*args, ok=True):
    p = subprocess.run(["node",base / "cli.js",*args],capture_output=True,text=True)
    assert (p.returncode == 0) == ok, (p.returncode,p.stderr)
    return p
def read_dir(p):
    return {f.name:f.read_bytes() for f in p.iterdir() if f.is_file()}

with tempfile.TemporaryDirectory() as temp:
    case = Path(temp)
    out = case / "result"
    double = ["open",base / "data/retrofit-demo.json",out]
    single = ["import",base / "data/dtu-meta.json",base / "data/dtu-readings.csv",out]
    cli(*double)
    (out / "operator-note.txt").write_text("field note")
    prior = read_dir(out)
    cli(*single)
    assert not (out/"residuals-2.csv").exists()
    assert (out/"operator-note.txt").read_bytes() == prior["operator-note.txt"]
    one = read_dir(out)
    cli(*single)
    assert read_dir(out) == one
    bad = case / "bad.csv"
    bad.write_text("pressure_pa,flow\n10,100\n20,130\n")
    cli("import",base/"data/dtu-meta.json",bad,out,ok=False)
    assert read_dir(out) == one
    (out/"residuals-2.csv").mkdir()
    cli(*double,ok=False)
    assert read_dir(out) == one
    (out/"residuals-2.csv").rmdir()
    cli(*double)
    assert read_dir(out)==prior
    print("2→1 clears stale CSV; unrelated note preserved; repeat byte-identical; invalid and blocked outputs keep previous generation; retry restores 2.")
    new = {name:data.decode() for name,data in one.items() if name!="operator-note.txt"}
    # Simulate an unexpected failure after at least one published file.
    import os
    replace = os.replace
    def fail_midwrite(src,dest):
        if Path(src).parent.name=="next" and Path(dest).name=="summary.json":
            raise OSError("simulated filesystem failure")
        return replace(src,dest)
    try:
        with patch("export_files.os.replace",side_effect=fail_midwrite):publish(out,new)
    except OSError:
        pass
    else:raise AssertionError("failure injection missing")
    assert read_dir(out)==prior
    # Kill a separate exporter after deleting the obsolete CSV, then retry by CLI.
    worker = """
import json,os,sys
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
from export_files import publish
real=os.replace
def stop(src,dst):
 if Path(src).parent.name=='next' and Path(dst).name=='summary.json': os._exit(77)
 return real(src,dst)
with patch('export_files.os.replace',side_effect=stop):publish(Path(sys.argv[1]),json.load(sys.stdin))
"""
    crash=subprocess.run([sys.executable,"-c",worker,out],input=json.dumps(new),cwd=base,text=True)
    assert crash.returncode==77 and (out/".pressure-fit-export-v1").exists()
    cli(*single)
    assert read_dir(out)==one and set(item.name for item in out.iterdir())==set(one)
    # Two real CLI writers race for one directory. Either complete generation is valid.
    writers=[subprocess.Popen(["node",base/"cli.js",*args],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE) for args in [double,single]*3]
    assert all(p.communicate()[1]==b"" and p.returncode==0 for p in writers)
    assert read_dir(out) in [one,prior]
    print("Injected mid-write exception rolled back. Killed writer recovered on next export. Six concurrent writers left one complete generation.")
