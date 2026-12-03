"""Run from the project directory, optionally specifying another snapshot."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np

project=Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
with TemporaryDirectory() as temp:
    root=Path(temp)
    def study(name,options):
        dest=root/name
        subprocess.run([sys.executable,"-B",project/"analyzer.py","study",dest,
                        "--seed","813","--axes","-1","--trials","12000",*map(str,options)],
                       check=True,capture_output=True)
        return json.loads((dest/"report.json").read_text())
    d=study("null",["--sigma",2,"--degree",0,"--angles-a",12,57,102,147,"--angles-b",12,17,22,27])
    for name,design in d["designs"].items():
        st=d["cases"][0]["plans"][name]["statistics"]
        phi=np.radians(2*np.array(design["angles_deg"]))
        x=np.column_stack([np.ones(4),np.cos(phi),np.sin(phi)])/2
        expected=4*np.linalg.inv(x.T@x)
        np.testing.assert_allclose(expected,design["covariance_stokes"],atol=2e-10)
        print(name,"predicted",st["predicted_linear_mse"],"measured",st["linear_mse"],
              "false resolved",st["axis_resolved_count"],"of 12000","axial MAE",st["axis_mae_resolved_deg"])
        assert st["axis_mae_resolved_deg"] is None
    twin=study("rotated",["--sigma",.75,"--degree",.5,"--angles-a",0,45,90,135,"--angles-b",18,63,108,153])
    pair=twin["cases"][0]["paired_B_minus_A"]
    print("global 18 degree rotation, paired difference",pair)
    assert abs(pair["mean"])<1e-12
    rank=study("rank2",["--angles-a",10,100,190,280])
    a=rank["designs"]["A"]
    first=rank["cases"][0]["plans"]["A"]["first_trial"]
    print("two distinct axes modulo 180:",a["rank"],first["axis_status"],first["stokes"])
    assert a["rank"]==2 and first["stokes"] is None
