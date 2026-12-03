"""Exercise both public CLIs, including corrupted and incomplete certificates."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def cli(script, *args, valid=True):
    proc = subprocess.run([sys.executable,"-B",str(ROOT/script),*map(str,args)],
                          capture_output=True,text=True)
    if valid:
        if proc.returncode:
            raise RuntimeError(proc.stderr)
        return json.loads(proc.stdout)
    if proc.returncode != 2 or "Traceback" in proc.stderr:
        raise AssertionError(f"expected clean rejection, got {proc.returncode}: {proc.stdout} {proc.stderr}")
    return proc.stderr.strip().splitlines()[-1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    out=parser.parse_args().output
    out.mkdir(exist_ok=True,parents=True)
    cases=[
        ("profile","hemisphere_xy_um.csv",["-.02",".02","-.02",".02"],".00001","um",50000),
        ("zero-budget","hemisphere_xy_um.csv",["-.02",".02","-.02",".02"],".00001","um",0),
        ("five-full","five_mm.csv",[-1,1,-1,1],"0","mm",800),
        ("five-budget","five_mm.csv",[-1,1,-1,1],"0","mm",230),
        ("point","five_mm.csv",[0,0,-1,-1],"0","mm",800),
        ("line","paired_mm.csv",["-.5",".5",0,0],"0","mm",800),
        ("circle","circle_mm.csv",[-1,1,-1,1],"0","mm",0)]
    summary={}
    for name, filename, domain, tol, unit, budget in cases:
        source=ROOT/"data"/filename
        path=out/(name+".json")
        options=["--box",*domain,"--tol",tol,"--unit",unit]
        report=cli("annulus.py",source,*options,"--budget",budget,"--certificate",path)
        checked=cli("check_cover.py",source,path,*options)
        assert checked["width_lower"]==report["width_lower"] and checked["coverage_leaves"]==report["splits"]+1
        if name=="five-full":
            assert checked["refinable_below_upper"]==0
        if name=="five-budget":
            assert checked["refinable_below_upper"]>0
        summary[name]={**checked,"certificate_bytes":path.stat().st_size}
    source=ROOT/"data/hemisphere_xy_um.csv"
    options=["--box","-.02",".02","-.02",".02","--tol",".00001","--unit","um"]
    packet=json.loads((out/"profile.json").read_text())
    failures={}
    mutations=[("missing-leaf","preorder",packet["preorder"][:-1]),
               ("extra-leaf","preorder",packet["preorder"]+"0"),
               ("unknown-node","preorder","Z"+packet["preorder"][1:]),
               ("false-lower","width_lower","0.010134"),
               ("false-upper","width_upper","0.010135"),
               ("wrong-contact","inner_contacts",["H000"]),
               ("infeasible","center",["1","1"]),
               ("coarse-tick","arithmetic_tick","0.000000000001"),
               ("wrong-stop","termination","arithmetic_resolution")]
    for label,field,value in mutations:
        altered=copy.deepcopy(packet)
        obj=altered if field=="preorder" else altered["result"]
        obj[field]=value
        path=out/(label+".json")
        path.write_text(json.dumps(altered))
        failures[label]=cli("check_cover.py",source,path,*options,valid=False)
    changed=out/"changed.csv"
    changed.write_bytes(source.read_bytes().replace(b"H000",b"TEST"))
    failures["changed-samples"]=cli("check_cover.py",changed,out/"profile.json",*options,valid=False)
    failures["different-box"]=cli("check_cover.py",source,out/"profile.json","--box",
                                  "0","0","0","0","--tol",".00001","--unit","um",valid=False)
    summary["rejections"]=failures
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    main()
