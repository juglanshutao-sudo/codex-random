"""Run the fixed semantic counterexample from evidence/V0-plan.md."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from part_model import make_part, read_play

part = make_part(read_play(ROOT / "examples/quay.xml"), ["ines"], 3)
cards = {c["id"]: c for scene in part["scenes"] for c in scene["parts"]}
target = cards["q06"]
observed = {"cue": target["cue"], "also_at": target["also_at"], "directions": target["directions"],
            "joint": target["roles"], "verse": target["lines"], "opening": [cards[k]["cue"] for k in ["q01", "r01", "b01"]]}
checks = {"previous_vocal_source": target["cue"]["id"] == "q04" and target["cue"]["text"] == "hold the light.",
          "repeated_ending": [c["id"] for c in target["also_at"]] == ["q02"],
          "clear_at_boundaries": observed["opening"] == [None, None, None],
          "silent_actions": len(target["directions"]) == 2,
          "joint_assignment": observed["joint"] == ["ines", "jean-luc"],
          "verse_and_stage": len(target["lines"]) == 2 and target["lines"][0][1]["kind"] == "stage"}
print(json.dumps({"observed": observed, "checks": checks}, indent=2, ensure_ascii=False))
sys.exit(0 if all(checks.values()) else 1)
