"""From project root: python evidence/calibration/run.py"""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

base=Path(__file__).resolve().parent
proto=json.loads(Path("examples/affine-calibration.json").read_text())
rows=[]
with TemporaryDirectory(dir=base) as tmp:
    tmp=Path(tmp)
    runs=[("pure",dict(rref=1000,vin=1,vout=.9,calibration={"gain_halfwidth":.19}))]
    for v in (.9,.975):
        for rho in (-.8,0,.8):
            runs.append((f"out-{v}_rho-{rho}",dict(proto,vout=v,calibration=dict(proto["calibration"],rho=rho))))
    for name,config in runs:
        path=tmp/"candidate.json"
        path.write_text(json.dumps(config))
        dest=base/name
        cmd=[sys.executable,"-m","bridge_ratio","calibration"]
        subprocess.run(cmd+[str(path),"--out",str(dest)],check=True,stdout=subprocess.DEVNULL)
        subprocess.run(cmd+[str(dest/"input.json"),"--out",str(tmp)],check=True,stdout=subprocess.DEVNULL)
        for file in ("input.json","case.json","distribution.csv"):
            assert (tmp/file).read_bytes()==(dest/file).read_bytes(),(name,file)
        r=json.loads((dest/"case.json").read_text())
        band=r["reference"]["mc"]["band"]
        match=abs(r["gum_variance"]-r["physical_projection_variance"])<=1e-9*max(1,r["gum_variance"])
        rows.append(dict(name=name,covariance_agrees=match,reference_band=band,
                         c2_mass_pass=(band[0]>=.94 and band[1]<=.96) if name!="pure" else None,
                         reference_upper_ohm=r["reference_quantiles_ohm"][1],round_trip_identical=True))
(base/"summary.json").write_text(json.dumps(rows,indent=2)+"\n")
print(json.dumps(rows,indent=2))
