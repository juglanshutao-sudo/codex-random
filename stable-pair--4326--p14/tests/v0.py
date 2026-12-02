"""Reproduce the feasibility experiment without the DA implementation."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oracle import blockers, enumerate_stable

profile = json.loads((ROOT / "fixtures/studio.json").read_text())
candidate = json.loads((ROOT / "fixtures/candidate.json").read_text())
report = enumerate_stable(profile)
assert report["stable_count"] == 4
assert all(["竹", "摄影"] in pairs for pairs in report["stable"])
assert all("织物" not in dict(pairs).values() for pairs in report["stable"])
print(f'有效分配 {report["feasible_count"]}，稳定分配 {report["stable_count"]}。')
print("每个稳定解都让竹进入摄影，织物空缺。")
print("候选方案阻塞对", sorted(blockers(profile, candidate)))
