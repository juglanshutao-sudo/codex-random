"""Replay the normal CLI against a temporary database using only the standard library."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def run(db, args, *, ok=True, plain=False):
    cmd = [sys.executable, "-B", str(ROOT / "mixwater.py"), "--book", str(db)]
    if not plain:
        cmd += ["--json"]
    proc = subprocess.run(cmd + list(map(str, args)), text=True, capture_output=True, cwd=ROOT,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"})
    assert proc.returncode == (0 if ok else 2), (args, proc.stdout, proc.stderr)
    if not ok:
        assert "Traceback" not in proc.stderr
        return json.loads(proc.stderr)["error"]
    return proc.stdout if plain else json.loads(proc.stdout)


def check(tmp):
    db = tmp / "shift.sqlite"
    sources = json.loads((ROOT / "references/published-readings.json").read_text())
    assert run(db, ["import","examples/published.json"]) == {"added_profiles":3,"added_runs":3}
    assert run(db, ["import","examples/published.json"]) == {"added_profiles":0,"added_runs":0}
    for r in sources["published_calibration_cases"]:
        pid = "summer-baguettes" if r["source"] == "field" else r["id"]
        row = run(db, ["history",pid])["runs"][0]
        assert row["factor_delta"] == r.get("expected_factor_delta_F", r.get("derived_factor_delta_F"))
        for k in ("room","flour","actual","water","preferment"):
            assert row.get(k) == r.get(k)
    print("published calibration    24 / 28 / 23 Δ°F, three separate profiles")
    straight = ["--unit","F","--flour",72,"--room",74,"--target",76]
    q = ["plan","guide-straight",*straight]
    plan_f = run(db,q)
    assert plan_f["water"] == 58 and plan_f["sample_count"] == 1
    c = lambda f: (f-32)/1.8
    cq = ["plan","guide-straight","--unit","C","--room",c(74),"--flour",c(72),"--target",c(76)]
    plan_c = run(db,cq)
    assert abs(plan_c["water"] - c(58)) < 1e-8 and abs(plan_c["factor_median_delta"] - 24/1.8) < 1e-8
    prefer = ["--unit","F","--room",68,"--flour",68,"--target",75,"--preferment",71]
    assert run(db,["plan","guide-preferment",*prefer])["water"] == 65
    print("historical planning      straight 58°F / 14.44444444°C; calibrated preferment 65°F")
    # Construct a second *separate* process for the 26-degree planning check.
    profile = ["profile","factor-26","--mode","preferment","--recipe","验证夹具","--mixer","测试",
               "--schedule","测试","--load","测试"]
    run(db,profile)
    row = ["record","factor-26","constructed-check","--on","2026-04-01","--unit","F","--room",68,
           "--flour",68,"--preferment",71,"--water",67,"--actual",75]
    assert run(db,row)["factor_delta"] == 26 and not run(db,row)["added"]
    assert run(db,["plan","factor-26",*prefer])["water"] == 67
    print("published planning case  preferment 67°F with a separate constructed 26 Δ°F factor")
    run(db,["import","examples/training.json"])
    mixed = run(db,["plan","house-white",*straight,"--available",57,60])
    assert mixed["factor_range_delta"] == [20,27] and mixed["water"] == 58 and mixed["water_range"] == [55,62]
    assert mixed["availability"] == {"range":[57,60],"median_status":"within","envelope_fits":False}
    assert mixed["extrapolated"] == []
    for lo, hi, status in [(60,70,"below"),(45,55,"above"),(55,62,"within")]:
        plan = run(db,["plan","house-white",*straight,"--available",lo,hi])
        assert plan["availability"]["median_status"] == status
    hot = run(db,["plan","house-white","--unit","C","--room",35,"--flour",20,"--target",25])
    assert "room" in hot["extrapolated"]
    print("mixed-scale envelope     3 constructed runs → 55–62°F, median 58°F; supply and warmer room flagged")
    failures = [
        ["record","summer-baguettes",*row[2:]],
        ["plan","hand-white",*straight], ["plan","no-such-profile",*straight], [*q,"--preferment",70],
        ["plan","guide-preferment",*straight], [*q,"--available",60,40], [*q,"--target","nan"],
        [*q,"--target","inf"], [*q,"--target",-1000], [*row,"--water",68], [*row,"--on","2026-02-31"],
        [*row,"--on","20260401"]]
    for args in failures:
        assert run(db,args,ok=False)
    print(f"invalid or unavailable   {len(failures)} error paths returned code 2 and actionable errors")
    before = run(db,["export"])
    backup = tmp / "backup.json"
    backup.write_text(json.dumps(before,ensure_ascii=False))
    clone = tmp / "reloaded.sqlite"
    run(clone,["import",backup])
    assert run(clone,["export"]) == before
    assert run(clone,q) == plan_f
    broken = json.loads(backup.read_text())
    broken["groups"].insert(0,{"profile":dict(broken["groups"][0]["profile"],id="must-rollback"),"runs":[]})
    broken["groups"][-1]["runs"].append({"id":"missing-readings"})
    backup.write_text(json.dumps(broken,ensure_ascii=False))
    run(db,["import",backup],ok=False)
    assert run(db,["export"]) == before
    print("durability               fresh process JSON export → import → same records and ticket; malformed import rolled back")
    demo = run(db,["demo"])
    assert demo["water"] == 63 and demo["profile"]["origin"] == "reported-bake"
    print("reported summer mix      next illustrative target 77°F → 63°F, n = 1")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="mixwater-") as d:
        check(Path(d))
