"""Paired scalar models, on the same physical apertures, with independent RS1 quadrature."""
import cmath
import csv
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
def model(settings):
    return json.loads(subprocess.run(["node",str(ROOT/"cli.mjs"),"-"],input=json.dumps(settings),
                      capture_output=True,text=True,check=True).stdout)

def simpson_rs1(s, n=512):
    # x = r². After angular integration, integrate z/2 * exp(ik(R-z)) *
    # (1/R-ik)/R² dx. This quadrature does not use the annular antiderivative.
    z=s["probeMm"]
    k=2*math.pi/(s["probeNm"]*1e-6)
    step=s["designNm"]*1e-6*s["focalMm"]/n
    terms=[]
    for j,bit in enumerate(s["mask"]):
        if bit=="0": continue
        for i in range(n+1):
            x=(j*n+i)*step
            radius=math.sqrt(z*z+x)
            weight=1 if i in (0,n) else (4 if i%2 else 2)
            integrand=z/(2*radius**2)*(1/radius-1j*k)*cmath.exp(1j*k*(radius-z))
            terms.append(weight*step*integrand/3)
    return complex(math.fsum(v.real for v in terms), math.fsum(v.imag for v in terms))

def main(dest):
    dest.mkdir(parents=True,exist_ok=True)
    base=json.loads((ROOT/"examples/odd16.json").read_text())
    demo=json.loads((ROOT/"examples/spherical32.json").read_text())
    cases={"default":base,"detuned":base|{"probeNm":665,"probeMm":97},
           "transparent_dark_fresnel":base|{"mask":"1"*16},"opaque":base|{"mask":"0"*16}}
    for f in (0.24,0.48,0.96):
        for shape,mask in (("odd","10"*16),("irregular","1101001000101001"*2)):
            ratio=f/demo["focalMm"]
            cases[f"{shape}-{f}"]=demo|{"mask":mask,"focalMm":f,"probeMm":0.16*ratio,
                                            "startMm":0.1*ratio,"endMm":0.22*ratio}
    high=base|{"mask":"10"*64,"designNm":100,"probeNm":2000,"focalMm":2,
               "probeMm":0.1,"startMm":0.1,"endMm":0.2,"points":201}
    cases["referee_alignment"]=high
    cases["referee_far_probe"]=high|{"probeMm":100,"startMm":100,"endMm":101,"points":5}
    summary={}
    with (dest/"paired-scans.csv").open("w",newline="") as raw:
        writer=csv.writer(raw)
        writer.writerow(["case","z_mm","fresnel_real","fresnel_imag","fresnel_I","rs1_real","rs1_imag","rs1_I"])
        for key,s in cases.items():
            r=model(s)
            p=r["probe"]
            sphere=r["spherical"]["probe"]
            direct=simpson_rs1(s)
            err=max(abs(sphere["real"]-direct.real),abs(sphere["imag"]-direct.imag))
            for fres,rs in zip(r["samples"],r["spherical"]["samples"],strict=True):
                writer.writerow([key,fres["zMm"],fres["real"],fres["imag"],fres["intensity"],
                                 rs["real"],rs["imag"],rs["intensity"]])
            rspeak=max(r["spherical"]["samples"],key=lambda v:v["intensity"])
            summary[key]={"inputs":s,"fresnel_I":p["intensity"],"rs1_I":sphere["intensity"],
                          "rs1_real":sphere["real"],"rs1_imag":sphere["imag"],
                          "quadrature_real":direct.real,"quadrature_imag":direct.imag,
                          "component_error":err,"reference_edge_rad":r["referenceEdgePhaseErrorRad"],
                          "fresnel_maxima_mm":[v["zMm"] for v in r["brightest"]],
                          "rs1_first_brightest_mm":rspeak["zMm"] if rspeak["intensity"]>0 else None,
                          "rs1_sample_max":rspeak["intensity"]}
            assert err<1e-6,(key,err)
    def fractional_change(key):
        v=summary[key]
        return abs(v["rs1_I"]-v["fresnel_I"])/v["fresnel_I"]
    assert fractional_change("default")<0.001
    assert fractional_change("referee_alignment")>0.5
    assert summary["opaque"]["rs1_I"] == 0
    # An all-open disk has one outer boundary, independently of its zone labels.
    s=cases["transparent_dark_fresnel"]
    z=s["probeMm"]; k=2*math.pi/(s["probeNm"]*1e-6)
    edge=math.sqrt(z*z+len(s["mask"])*s["designNm"]*1e-6*s["focalMm"])
    disk=1-z/edge*cmath.exp(1j*k*(edge-z))
    sr=summary["transparent_dark_fresnel"]
    assert abs(complex(sr["rs1_real"],sr["rs1_imag"])-disk)<1e-8
    (dest/"paired-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(f"{len(summary)} matched experiments; RS1 max component error {max(v['component_error'] for v in summary.values()):.4g}")
    for key in ("default","odd-0.24","referee_alignment","referee_far_probe"):
        v=summary[key]
        print(f"{key}: Fresnel {v['fresnel_I']:.7g}, RS1 {v['rs1_I']:.7g}")

if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: python study/compare_models.py OUT")
    main(Path(sys.argv[1]))
