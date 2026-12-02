"""Independent force-method benchmark for a once-redundant crossed rectangular panel."""
import csv
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run_cli(data, *args):
    run = subprocess.run([sys.executable,str(ROOT/"lattice.py"),"-",*args],
                         input=json.dumps(data),text=True,capture_output=True,check=True)
    return json.loads(run.stdout)


def base_forces(c, s, b_x, c_x, c_y, d_x, d_y):
    # Remove AC. Joint C resolves CD and BC. Joint D gives BD and DA; B gives AB.
    bd = -(d_x+c_x)/c
    return {"AB":b_x-c*bd, "BC":c_y, "CD":c_x, "DA":d_y-s*bd, "BD":bd, "AC":0.}


def force_method(data, case, span, height):
    diag = math.hypot(span,height)
    c,s = span/diag,height/diag
    loads = data["cases"][case]
    primary = base_forces(c,s,loads.get("B",(0,0))[0],*loads.get("C",(0,0)),*loads.get("D",(0,0)))
    redundant = base_forces(c,s,0,-c,-s,0,0)
    redundant["AC"] = 1.
    lengths = {"AB":span, "BC":height, "CD":span, "DA":height, "BD":diag, "AC":diag}
    flexibility = {m:l/(data["members"][m]["E"]*data["members"][m]["A"]) for m,l in lengths.items()}
    numerator = math.fsum(primary[m]*n*flexibility[m] for m,n in redundant.items())
    denominator = math.fsum(n*n*flexibility[m] for m,n in redundant.items())
    x = -numerator/denominator
    return {m:primary[m]+x*n for m,n in redundant.items()}


def check(value, threshold, context):
    if not abs(value) <= threshold:
        raise ValueError(f"benchmark failed at {context}: {value} exceeds {threshold}")


def main():
    rows = csv.writer(sys.stdout,lineterminator="\n")
    rows.writerow(["span_m","AC_area_multiplier","case","AC_solver_N","AC_force_method_N",
                   "max_force_oracle_error_N","external_minus_2U_J","cross_work_J",
                   "max_cross_work_error_J","max_superposition_error_N"])
    for span in (1.,2.,4.):
        order = []
        for area_scale in (.1,1.,10.):
            data = json.loads((ROOT/"examples/crossed_panel.json").read_text())
            data["nodes"]["B"][0]=data["nodes"]["C"][0]=span
            data["members"]["AC"]["A"] *= area_scale
            report = run_cli(data)["cases"]
            mutual = run_cli(data,"--work","east","west")["mutual_work"]
            cross_error = mutual["max_abs_difference_J"]
            linear_error = max(abs(report["east"]["axial_N"][m]+report["west"]["axial_N"][m]
                                   -report["together"]["axial_N"][m]) for m in data["members"])
            check(cross_error,1e-10,(span,area_scale,"cross work"))
            check(linear_error,1e-8,(span,area_scale,"superposition"))
            order.append(abs(report["east"]["axial_N"]["AC"]))
            for case in data["cases"]:
                ans = report[case]
                truth = force_method(data,case,span,3.)
                force_error = max(abs(ans["axial_N"][m]-n) for m,n in truth.items())
                energy_error = math.fsum(f*u for node,vector in data["cases"][case].items()
                                        for f,u in zip(vector,ans["displacement_m"][node]))-2*ans["strain_energy_J"]
                check(force_error,1e-8,(span,area_scale,case,"force method"))
                check(energy_error,1e-10,(span,area_scale,case,"energy"))
                rows.writerow([span,area_scale,case,ans["axial_N"]["AC"],truth["AC"],force_error,
                               energy_error,mutual["force_a_on_displacement_b_J"],cross_error,linear_error])
        if not order[0] < order[1] < order[2]:
            raise ValueError(f"nonmonotonic AC response at span {span}: {order}")


if __name__=="__main__":
    main()
