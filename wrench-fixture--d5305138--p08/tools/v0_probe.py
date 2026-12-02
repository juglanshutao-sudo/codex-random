"""Re-run the frozen mathematical protocol; never imports historical results."""
from datetime import datetime, timezone
from pathlib import Path
import platform
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy
import scipy
from wrench_fixture import __version__
from wrench_fixture.model import Design, write_json
from wrench_fixture.solver import solve, ray_capacity, robust_box, force_closure, force_domain
from wrench_fixture.verify import verify_witness

ROOT = Path(__file__).resolve().parents[1]
design = Design.load(ROOT/"examples/opposed_jaws.json")
vertical = solve(design,[0,-20,0])
torque = solve(design,[0,0,1])
counter = solve(design,[0,-30,.8])
capacity = ray_capacity(design,[0,-20,0])
box = robust_box(design,[0,-20,0],[0,2,.1])
domain = force_domain(design,0,24)
assert vertical["status"] == "feasible" and abs(vertical["total_normal_n"]-40)<1e-7
assert torque["status"] == "feasible" and abs(torque["contacts"][0]["force_n"][1]-10)<1e-7
assert counter["status"] == "infeasible_certified" and verify_witness(design,[0,-30,.8],counter["witness"])["passed"]
assert abs(capacity["factor"]-2)<1e-7 and abs(box["scale_margin"]-5)<1e-7
assert abs(domain["area_n2"]-3200)<1e-6
data = {"executed_utc":datetime.now(timezone.utc).isoformat(),"version":__version__,"phase":"post-environment-replacement recovery run",
        "protocol":"docs/design.md","status":"all_frozen_analytic_checks_passed","design_sha256":design.digest,
        "environment":{"python":platform.python_version(),"numpy":numpy.__version__,"scipy":scipy.__version__},
        "vertical":vertical,"positive_external_torque":torque,"capacity":capacity,"box_margin":box["scale_margin"],
        "box_verified":box["margin_verified"],"force_slice_area_n2":domain["area_n2"],"force_slice_vertices":domain["vertices"],
        "force_closure":force_closure(design),
        "heuristic_counterexample":{"naive_total_friction_capacity_n":40,"external_vertical_n":30,"external_moment_nm":.8,
                                    "analytic_required_left_tangent_n":23,"left_tangent_cap_n":20,"result":counter},
        "scope":"synthetic deterministic mathematical cases; no hardware experiment"}
write_json(ROOT/"evidence/v0-results.json",data)
print({"status":data["status"],"normal_n":vertical["total_normal_n"],"alpha":capacity["factor"],"rho":box["scale_margin"],
       "area_n2":domain["area_n2"],"certificate_gap":counter["witness"]["verification"]["gap"]})
