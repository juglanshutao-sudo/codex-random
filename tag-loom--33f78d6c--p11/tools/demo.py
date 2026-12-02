"""Run the full review loop into a new directory and leave editable artifacts."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def main(directory):
    directory.mkdir(parents=True)
    def call(store, *cmd):
        return subprocess.check_output([sys.executable, "-B", str(ROOT/"loom.py"), str(directory/store), *map(str,cmd)],
                                       text=True, encoding="utf-8")
    name = "desk.sqlite"
    meta = json.loads(call(name, "train", ROOT/"data/train.jsonl"))
    intake = json.loads(call(name, "route", ROOT/"examples/inbox.jsonl"))
    before = json.loads(call(name, "show", "memo-047"))
    call(name, "review", "memo-047", "--at", "0", "--label", "digitization", "--actor", "desk-A",
         "--reason", "制像台需要参考副本，本工单应交扫描组。")
    call(name, "review", "memo-044", "--at", "0", "--exclude", "--actor", "desk-A",
         "--reason", "饮品便笺与三个档案队列无关。")
    for kind in ("audit","training"):
        (directory/(kind+".jsonl")).write_text(call(name,"export",kind),encoding="utf-8")
    updated = json.loads(call("next.sqlite", "train", directory/"training.jsonl"))
    after = json.loads(call(name, "show", "memo-047"))
    print(json.dumps({"training_before":meta["documents"], "model_before":meta["model_id"],
        "intake":intake["documents"], "inspection_before_review":before["prediction"],
        "persisted_correction":after["history"], "training_after":updated["documents"],
        "model_after":updated["model_id"], "pending":[r["id"] for r in json.loads(call(name,"queue"))]},
        indent=2,ensure_ascii=False))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python tools/demo.py NEW_DIRECTORY")
    main(Path(sys.argv[1]))
