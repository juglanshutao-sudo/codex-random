"""Black-box exercise of the packaged CLI, geometrical oracles and rejection cases."""
import csv
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inspect_stl import inspect, measure_ray


def run(*args, success=True):
    p = subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,capture_output=True,text=True)
    assert (p.returncode==0) == success,(args,p.stdout,p.stderr)
    return p


with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    image=ROOT/"examples/harbor.png"
    cal=ROOT/"examples/orsl_550nm.csv"
    out=work/"harbor"
    run("relief.py","build",image,cal,out,"--width",72,"--samples",60,"--layer",.12)
    replay=json.loads((out/"report.json").read_text())
    expected=json.loads((ROOT/"examples/harbor/report.json").read_text())
    assert replay["stl_sha256"] == expected["stl_sha256"]
    assert hashlib.sha256((ROOT/"examples/harbor/plate.stl").read_bytes()).hexdigest()==expected["stl_sha256"]
    for name in ("contrast.png","transmission.png","relief-light.png"):
        with Image.open(out/name) as im, Image.open(ROOT/"examples/harbor"/name) as saved:
            assert np.array_equal(np.array(im),np.array(saved))
    banner=work/"banner.png"
    pixels = np.tile(np.arange(160) % 2 * 255, (40,1)).astype("uint8")
    Image.fromarray(pixels).save(banner)
    coarse=work/"coarse"
    run("relief.py","build",banner,cal,coarse,"--width",80,"--samples",2,"--layer",0)
    info = json.loads((coarse/"report.json").read_text())
    assert info["preview_width_height"] == [512,128]
    assert info["preview_mae_pp"] > info["mae_total_pp"] + 0.5
    for filename in ("contrast.png","transmission.png","relief-light.png","spatial-error.png"):
        with Image.open(coarse/filename) as panel:
            assert panel.size == (512,128)
    print("4:1 coarse mesh preserves plate aspect; spatial and node errors",info["preview_mae_pp"],info["mae_total_pp"])
    wedge=work/"wedge"
    run("relief.py","wedge",wedge,"--steps",1,2,3,4)
    _,_,tri=inspect(wedge/"wedge.stl")
    with (wedge/"readings-template.csv").open() as f:
        rows=list(csv.DictReader(f))
    for row in rows:
        assert measure_ray(tri,float(row["center_x_mm"]),float(row["center_y_mm"]))==float(row["thickness_mm"])
    assert abs(measure_ray(tri,8.25,3.5)-1.25)<1e-7
    print("Measured STL wedge centers at x=4,13,22,31 mm: 1,2,3,4 mm. Ramp x=8.25: 1.25 mm.")
    # Four corners in reading order: white, black / black, white (third column breaks symmetry).
    image=work/"corners.png"
    Image.fromarray(np.array([[255,0,0],[0,0,255]],dtype="uint8")).save(image)
    for view,wanted in (("flat",4),("relief",1)):
        test=work/view
        run("relief.py","build",image,cal,test,"--tone","absolute","--view",view,"--width",12,"--layer",0)
        geo,_,tri=inspect(test/"plate.stl")
        assert np.isclose(measure_ray(tri,0,8),wanted)
        data=json.loads((test/"report.json").read_text())
        assert (data["vertices_above_bright_limit"],data["vertices_below_dark_limit"])==(2,4)
        assert data["mae_layer_and_STL_pp"]<1e-10
    print("Back reading and relief reading: asymmetric STL ray optically reverses; saturated lights/darks = 2/4.")
    invalid=work/"bad.csv"
    for rows in ("1,2,0,10\n2,3,0,10","1,2,2,10\n2,1,0,10","1,nan,0,10\n2,1,0,10"):
        invalid.write_text("thickness_mm,signal,dark,open\n"+rows)
        run("relief.py","build",image,invalid,work/"failed",success=False)
        assert not (work/"failed").exists()
    run("relief.py","build",image,cal,work/"failed","--layer",8,success=False)
    run("relief.py","build",image,cal,out,success=False)
    broken=work/"damaged.stl"
    raw=bytearray((wedge/"wedge.stl").read_bytes())
    struct.pack_into("<I",raw,80,struct.unpack_from("<I",raw,80)[0]-1)
    broken.write_bytes(raw[:-50])
    assert "open seam" in run("inspect_stl.py",broken,success=False).stderr
    print("Rejected inverted measurements, dead signal, NaN, unreachable layers, existing output and an open seam.")
    print(f'Harbor: {replay["geometry"]["facets"]} facets; MAE {replay["mae_total_pp"]:.6f} percentage points; peak STL thickness error {replay["max_stl_roundtrip_mm"]:.3g} mm.')
