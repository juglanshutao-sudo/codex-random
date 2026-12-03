"""Replay the named-dart surgery worksheet through the ordinary CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

base = Path(__file__).resolve().parent
def run(op, example, *args, ok=True):
    return subprocess.run([sys.executable, "-B", str(base / "ribbon.py"), op,
                           str(base / "examples" / (example+".json")), *args],
                          text=True, capture_output=True, check=ok)

def compact(t):
    return " ".join(f"{k}={t[k]}" for k in ("V","E","F","C","chi_ribbon","chi_capped","genus_sum"))

def main():
    print("同一对环的两种穿线")
    for example in ("interlaced","unlinked"):
        record = json.loads(run("inspect", example).stdout)
        print(example, compact(record["total"]), "面轨道", [x["darts"] for x in record["components"][0]["boundaries"]])
    print("\n具名手术")
    for op, sample, edge in [("contract","sage-theta","two"),
                              ("contract","interlaced","meridian"),
                              ("delete","disjoint","bridge")]:
        r = json.loads(run(op, sample, edge).stdout)
        w = r["witness"]
        print(f"{op} {sample} {edge} · 删除半边 {w['removed_darts']}")
        print(" ", w["rotations_before"], "→", w["rotations_after"])
        print(" ", compact(r["before"]), "→", compact(r["after"]["total"]))
    r = json.loads(run("double-dual","disjoint").stdout)["witness"]
    print("\n双对偶顶点对应",r["vertex_map"],"原名半边逐项后继对",r["successor_checks"])
    bad = run("inspect","broken",ok=False)
    print("\n错误输入",bad.returncode,bad.stderr.strip())

    print("\n三步手术记录 · 复核磁盘文件")
    cli = [sys.executable, "-B", str(base/"ribbon.py")]
    source = base/"examples/disjoint.json"
    plan = base/"examples/itinerary.json"
    with tempfile.TemporaryDirectory() as temp:
        record = Path(temp)/"journey.json"
        with record.open("w", encoding="utf-8") as output:
            subprocess.run(cli + ["compose", source, plan], stdout=output, check=True)
        receipt = json.loads(subprocess.check_output(cli + ["verify", record, "--source", source,
                                                           "--plan", plan]))
        print("操作", receipt["operations"])
        print("记录 SHA-256", receipt["journal_sha256"])
        journal = json.loads(record.read_text())
        for step in journal["steps"]:
            print(" ", step["number"], step["operation"], compact(step["euler"]))
        print("半边 p 的去向", journal["provenance"]["darts"]["p"])
        print("半边 B 的去向", journal["provenance"]["darts"]["B"])
        print("分裂来源", journal["steps"][0]["discs"]["hub/split"])
        print("孤点来源", journal["provenance"]["final_discs"]["atoll"])
        stale = subprocess.run(cli + ["verify", record, "--plan", base/"examples/stale-plan.json"],
                               text=True, capture_output=True)
        print("错误计划", stale.returncode, stale.stderr.strip())

if __name__ == "__main__":
    main()
