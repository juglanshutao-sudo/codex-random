"""Prepared Room: run, inspect, branch, export and replay a discrete schedule."""
import argparse
import json
from pathlib import Path
import sys
from model import Room, Invalid, require

BASE = Path(__file__).resolve().parent


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2)


def scenario(doc):
    require(isinstance(doc,dict) and type(doc.get("format")) is int and doc["format"] == 1 and
            isinstance(doc.get("events"),list) and isinstance(doc.get("participants"),list)
            and isinstance(doc.get("title"),str), "场景格式不正确，应包含 format、title、tx、participants、events")
    room = Room(doc.get("tx"), doc["participants"])
    return room


class Timeline:
    """Record accepted events at the same boundary in scripted and manual runs."""

    def __init__(self, doc):
        self.doc = doc
        self.room = scenario(doc)
        self.rows = []
        self.cuts = {}

    def step(self, command):
        words = command.split() if isinstance(command,str) else []
        marker = words[1] if len(words) == 2 and words[0] == "mark" else None
        require(marker not in self.cuts,"观察点重复")
        before = {p:len(n.log) for p,n in self.room.nodes.items()}
        result = self.room.step(command)
        writes = {p:n.log[before[p]:] for p,n in self.room.nodes.items() if len(n.log) != before[p]}
        if marker is not None:
            self.cuts[marker] = self.room.snapshot()
        self.rows.append({"step":len(self.rows)+1,"event":command,"result":result,"writes":writes})
        return result

    def trace(self):
        return {"format":"prepared-room/replay/2",
                "scenario":{**self.doc,"events":[row["event"] for row in self.rows]},
                "steps":self.rows,"cuts":self.cuts,"final":self.room.snapshot()}


def run(doc):
    timeline = Timeline(doc)
    for ix, command in enumerate(doc["events"],1):
        try:
            timeline.step(command)
        except Invalid as exc:
            raise Invalid(f"事件 {ix} {command!r} · {exc}") from exc
    return timeline.trace()


def replay(doc):
    require(isinstance(doc,dict) and doc.get("format") in ("prepared-room/replay/1","prepared-room/replay/2"),
            "文件不是受支持的回放")
    trace = run(doc.get("scenario"))
    expected = trace
    if doc["format"] == "prepared-room/replay/1":
        expected = {**trace,"format":doc["format"],
                    "steps":[{k:v for k,v in row.items() if k != "writes"} for row in trace["steps"]]}
    def canonical(value):
        return json.dumps(value,sort_keys=True,allow_nan=False,separators=(",",":"))
    require(canonical(expected) == canonical(doc),"回放与逐步重算结果不同")
    return trace


def describe(snapshot):
    for who,n in snapshot["nodes"].items():
        log = " → ".join(n["log"]) or "∅"
        state = n["log"][-1] if n["log"] else "ACTIVE"
        if not n["online"]:
            meaning = "宕机"
        elif n["pending"]:
            meaning = f"已收 {n['pending']}，待落盘"
        elif state == "PREPARED":
            meaning = "等待决定，可查询"
        elif state == "BEGIN":
            meaning = f"已收票 {n['votes'] or '∅'}"
        elif state == "ACTIVE":
            meaning = "可投票" if n["invited"] else "尚未收请求，可中止"
        else:
            meaning = "终局"
        print(f"  {who:<4} {log:<25} {meaning}")
    packets = [f"{t}/{s}→{d} {kind}" for t,s,d,kind in snapshot["network"]]
    print("  网络  " + (" | ".join(packets) or "∅"))


def display(trace):
    print(f"\n{trace['scenario']['title']}  /  {trace['scenario']['tx']}\n")
    for row in trace["steps"]:
        print(f"{row['step']:02d}  {row['event']:<24} {row['result']}")
        if row["event"].split()[0] == "mark":
            describe(trace["cuts"][row["event"].split()[1]])
    print("\n终止调度时")
    describe(trace["final"])


def write_new(path, value):
    with open(path,"x",encoding="utf-8") as out:
        out.write(dump(value)+"\n")


def stepper(doc):
    timeline = Timeline(doc)
    room = timeline.room
    ix = 0
    print("回车/n 下一步 | all 跑完 | do 事件 插入一步 | show [节点] | save 路径 | q 退出")
    print(doc["title"])
    describe(room.snapshot())
    while True:
        ahead = doc["events"][ix] if ix < len(doc["events"]) else "脚本已结束"
        try:
            raw = input(f"[{len(timeline.rows):02d} · {ahead}] > ").strip()
        except EOFError:
            break
        op, _, arg = raw.partition(" ")
        try:
            if op in ("q","quit"):
                break
            if op == "show":
                if arg:
                    print(dump(room.local(arg)))
                else:
                    describe(room.snapshot())
            elif op == "save":
                write_new(arg,timeline.trace())
                print("已保存已执行前缀")
            elif op in ("","n","all","do"):
                count = len(doc["events"])-ix if op == "all" else 1
                if not count or (op != "do" and ix == len(doc["events"])):
                    print("脚本已结束，可插入事件或保存")
                    continue
                for _ in range(count):
                    event = arg if op == "do" else doc["events"][ix]
                    print(timeline.step(event))
                    if op != "do":
                        ix += 1
                describe(room.snapshot())
            else:
                print("可用命令 n / all / do / show / save / q")
        except (Invalid,OSError) as exc:
            print(f"本步未执行 · {exc}")


def witness():
    report = {}
    for end in ("commit","abort"):
        trace = run(load(BASE/"examples"/f"witness-{end}.json"))
        cut = trace["cuts"]["WAIT"]
        report[end] = {"local":cut["nodes"]["A"],"coordinator_log":cut["nodes"]["C"]["log"],
                       "final":{p:n["log"] for p,n in trace["final"]["nodes"].items()}}
        require(all(n[-1] == end.upper() for n in report[end]["final"].values()), "见证未收敛")
    require(report["commit"]["local"] == report["abort"]["local"], "A 的完整局部投影不同")
    return report


def main():
    parser = argparse.ArgumentParser(description="准备之后 · 单事务两阶段提交实验室")
    commands = parser.add_subparsers(dest="mode",required=True)
    for mode in ["run","step","replay"]:
        sub = commands.add_parser(mode)
        sub.add_argument("file",type=Path)
        if mode == "run":
            sub.add_argument("--export",type=Path)
    w = commands.add_parser("witness")
    w.add_argument("--json",action="store_true")
    args = parser.parse_args()
    if args.mode == "witness":
        result = witness()
        if args.json:
            print(dump(result))
        else:
            print("WAIT · A 的两份完整本地观测逐项相等")
            print(" → ".join(result["commit"]["local"]["history"]))
            for end,row in result.items():
                print(f"  C 在截点的日志 {row['coordinator_log']}    恢复后 A {row['final']['A']}")
        return
    doc = load(args.file)
    if args.mode == "step":
        stepper(doc)
        return
    if args.mode == "replay":
        trace = replay(doc)
        print("回放吻合")
    else:
        trace = run(doc)
        if args.export:
            write_new(args.export,trace)
    display(trace)


if __name__ == "__main__":
    try:
        main()
    except (Invalid,OSError,ValueError) as exc:
        print(f"错误 · {exc}",file=sys.stderr)
        sys.exit(2)
