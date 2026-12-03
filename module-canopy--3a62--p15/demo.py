"""Walk through the installed CLI using a labelled C5 substitution."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
GRAPH = "examples/courtyard.json"


def invoke(*args, expected=0):
    proc = subprocess.run([sys.executable, "-B", "canopy.py", *map(str,args)], cwd=ROOT,
                          text=True, capture_output=True)
    if proc.returncode != expected:
        raise RuntimeError(f"canopy {args}: exit {proc.returncode}; {proc.stderr}")
    return json.loads(proc.stdout) if proc.stdout else proc.stderr.strip()


def walk(node, indent=""):
    if "vertex" in node:
        print(indent + node["vertex"])
        return
    quotient = " ".join(f"{a}–{b}" for a,b in node["edges"]) or "∅"
    print(f"{indent}{node['kind']}  商边 {quotient}")
    for child in node["children"]:
        walk(child, indent+"  ")


def show(title, value):
    print(title)
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    certificate = invoke("decompose", GRAPH)
    print("五个院落的环形通道；每条商边连接两组中的全部顶点。子节点从 0 编号。")
    walk(certificate["root"])
    show("三座北楼", invoke("query", GRAPH, "北一","北二","北三"))
    show("只选前两座北楼", invoke("query", GRAPH, "北一","北二"))
    show("跨院选北一和桥甲", invoke("query", GRAPH, "北一","桥甲"))
    with TemporaryDirectory(prefix="p15-3a62-demo-") as tmp:
        file = Path(tmp) / "tree.json"
        file.write_text(json.dumps(certificate), encoding="utf-8")
        rebuilt = invoke("expand", file)
        print(f"从证书恢复 {len(rebuilt['edges'])} 条带标签边。")
        show("对照原图", invoke("verify", GRAPH, file))
        # A different prime C5 on the same leaves. Swapping positions 0 and 1
        # changes only the incident quotient edges, preserving valid primeness.
        swap = {0:1,1:0,2:2,3:3,4:4}
        certificate["root"]["edges"] = [[swap[i],swap[j]] for i,j in certificate["root"]["edges"]]
        file.write_text(json.dumps(certificate), encoding="utf-8")
        show("调换商图的两个端点后，第一处边差异", invoke("verify", GRAPH, file, expected=1))
    print(invoke("decompose", "examples/bad-duplicate.json", expected=2))

    report = invoke("impact", "examples/square.json", "examples/path4.json")
    print("\n方环拆除边 0–3 后")
    for row in report["lost"]:
        w = row["in_other_graph"]
        print(f"失去 {row['members']}：外点 {w['splitter']} 连 {w['adjacent']}，跳过 {w['nonadjacent']}。")
    for row in report["changed"]:
        print(f"保留 {row['members']}，商图由 {row['before']['kind']} 变为 {row['after']['kind']}。")
    with TemporaryDirectory(prefix="p15-3a62-replay-") as tmp:
        f = Path(tmp) / "impact.json"
        f.write_text(json.dumps(report), encoding="utf-8")
        revised = invoke("apply", "examples/square.json", f)
        restored = invoke("apply", "examples/path4.json", f, "--reverse")
        print(f"已校验报告并双向重放：正向 {len(revised['edges'])} 条边，逆向 {len(restored['edges'])} 条边。")
        labels = [f"λ{i}" for i in range(17)]
        p17 = {"vertices":labels,"edges":[[labels[i],labels[i+1]] for i in range(16)]}
        gfile = Path(tmp) / "p17.json"
        tfile = Path(tmp) / "p17.tree.json"
        gfile.write_text(json.dumps(p17), encoding="utf-8")
        tree = invoke("decompose", gfile)
        tfile.write_text(json.dumps(tree), encoding="utf-8")
        check = invoke("verify", gfile, tfile)
        print(f"P17 的根为 {tree['root']['kind']}，重开证书核对了 {check['pairs_checked']} 对顶点。")
