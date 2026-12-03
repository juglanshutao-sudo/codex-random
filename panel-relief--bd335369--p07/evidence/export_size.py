"""Exercise the public CLI with reproducible, byte-sized tournament rosters."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 256 * 1024
PROGRAM = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "panel.py")


def compact(data):
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def make_roster(target):
    roster = json.loads((ROOT / "samples" / "two-calls.json").read_text())
    extra = [f"I{i:04}-" + "A" * 74 for i in range(3000)]
    roster["school_ids"].extend(extra)
    remaining = target - len(compact(roster))
    while remaining > 83:
        i = len(roster["school_ids"])
        roster["school_ids"].append(f"X{i:04}-" + "B" * 74)
        remaining -= 83
    if 0 < remaining < 4:
        roster["school_ids"][-1] = roster["school_ids"][-1][:-4]
        remaining += 4
    if remaining:
        roster["school_ids"].append("Z" * (remaining - 3))
    raw = compact(roster)
    assert len(raw) == target
    return raw


def call(data, *args):
    return subprocess.run([sys.executable, PROGRAM, "-", *args], input=data, capture_output=True)


def probe(target):
    raw = make_roster(target)
    first = call(raw, "--absent", "梁知", "--next-input")
    second = call(first.stdout, "--absent", "许嘉", "--json") if first.stdout else None
    print(f"输入 {target} B；退出 {first.returncode}；标准输出 {len(first.stdout)} B")
    if first.stderr:
        print(f"  导出诊断：{first.stderr.decode('utf-8').strip()}")
    if second is not None:
        print(f"  追加许嘉缺席，重开退出 {second.returncode}")
        if second.stderr:
            print(f"  重开诊断：{second.stderr.decode('utf-8').strip()}")
    if target == LIMIT:
        return first.returncode == 2 and not first.stdout and b"256 KiB" in first.stderr
    if first.returncode or len(first.stdout) > LIMIT or second is None or second.returncode:
        return False
    assert json.loads(first.stdout)["school_ids"] == json.loads(raw)["school_ids"]
    changes = [row["judge"] for row in json.loads(second.stdout)["changes"]]
    print("  重开后的逐人通知：" + "、".join(changes))
    return changes == ["罗菁"]


if __name__ == "__main__":
    observations = [probe(target) for target in (249839, LIMIT - 1, LIMIT)]
    sys.exit(0 if all(observations) else 1)
