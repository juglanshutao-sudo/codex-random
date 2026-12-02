"""Independent thermodynamic comparison via CLI, using the PsychroLib SI reference."""
import csv
import io
import json
import math
from pathlib import Path
import subprocess
import sys

from scipy.optimize import brentq
import psychrolib as psy


ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
psy.SetUnitSystem(psy.SI)


def product(case):
    result = subprocess.run([sys.executable, str(ROOT / "fog_mixer.py"), "-", "--json"],
                            input=json.dumps(case), text=True, capture_output=True, check=True)
    return json.loads(result.stdout)


def scenario(p, streams):
    return dict(pressure_kpa=p, streams=[dict(temperature_c=t, rh_percent=r, dry_flow_kg_s=m)
                                         for t,r,m in streams])


def reference(case):
    p = 1000.0 * case["pressure_kpa"]
    streams = case["streams"]
    total = math.fsum(s["dry_flow_kg_s"] for s in streams)
    w = h = 0.0
    for s in streams:
        t = s["temperature_c"]
        f = s["dry_flow_kg_s"] / total
        # Use the public saturation property directly to preserve fully dry inputs.
        pv = s["rh_percent"]/100 * psy.GetSatVapPres(t)
        wi = 0.621945*pv/(p-pv)
        w += f * wi
        h += f * (1006*t + wi*(2501000+1860*t))
    t = (h - 2501000*w)/(1006+1860*w)
    def sat(t):
        ps = psy.GetSatVapPres(t)
        return 0.621945*ps/(p-ps)
    if w <= sat(t)*(1+1e-12):
        return t, w, 0.0
    def residual(x):
        gas = min(w, sat(x))
        return 1006*x + gas*(2501000+1860*x) + (w-gas)*4186*x - h
    t = brentq(residual, t, max(s["temperature_c"] for s in streams), xtol=1e-12)
    return t, sat(t), w-sat(t)


def main():
    maxima = [0.0]*3
    fog = 0
    for p in (50,101.325,120):
        for a,b in ((0,60),(0.01,0.02),(8,43)):
            for rh in (0,65,93,100):
                for f in (0.0,0.33,0.82,1.0):
                    c = scenario(p, [(a,rh,1-f),(b,rh,f),(23,17,0)])
                    r = product(c)["outlet"]
                    e = reference(c)
                    actual = r["temperature_c"], r["vapor_kg_kg_da"], r["liquid_kg_kg_da"]
                    for i,(v,z) in enumerate(zip(actual,e)):
                        maxima[i] = max(maxima[i], abs(v-z))
                    assert (r["phase"]=="fog") == (e[2]>1e-12)
                    fog += r["phase"]=="fog"
    assert all(error <= limit for error, limit in zip(maxima, (0.002, 0.0001, 0.000001)))
    print("144 CLI comparisons; fog cases",fog,"absolute maxima [degC, kg/kg, kg/kg]",maxima)
    raw = subprocess.check_output([sys.executable, str(ROOT/"demo.py"), "--csv"], text=True)
    rows = list(csv.DictReader(io.StringIO(raw)))
    assert len(rows) == 303
    actual = product(json.loads((ROOT/"examples/air-handler.json").read_text()))["outlet"]
    wb = psy.GetTWetBulbFromHumRatio(actual["temperature_c"],actual["vapor_kg_kg_da"],101325)
    print("ASHRAE example 4 dry/wet bulb",actual["temperature_c"],wb)
    print("ASHRAE Table 5 [deg C, model W, table W, delta g/kg]")
    for temp, table in ((0,0.0037900),(20,0.014761),(30,0.027333),(50,0.086863),(60,0.15354)):
        r = product(scenario(101.325,[(temp,100,.4),(temp,100,.6)]))["outlet"]
        model = r["vapor_kg_kg_da"]
        print(temp,model,table,(model-table)*1000)
    a = 0.0939
    c = scenario(101.325,[(5,80,1-a),(35,80,a)])
    print("9.390% warm share model phase, PsychroLib reference liquid",
          product(c)["outlet"]["phase"],reference(c)[2])


if __name__ == "__main__":
    main()
