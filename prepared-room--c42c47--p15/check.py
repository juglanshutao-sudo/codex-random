"""An external scheduler and log oracle. Only Room.step implements the protocol."""
import argparse
from collections import Counter, deque
import json
from model import Room, Node, Invalid


class Violation(AssertionError):
    pass


def audit(logs):
    c = logs["C"]
    others = [records for who,records in logs.items() if who != "C"]
    if c not in (["BEGIN"],["BEGIN","ABORT"],["BEGIN","COMMIT"]):
        raise Violation("协调者日志非法")
    allowed = ([],["PREPARED"],["ABORT"],["PREPARED","ABORT"],["PREPARED","COMMIT"])
    if any(records not in allowed for records in others):
        raise Violation("参与者日志非法")
    finals = {r for records in logs.values() for r in records if r in ("COMMIT","ABORT")}
    if len(finals) > 1:
        raise Violation("终局出现 COMMIT/ABORT 分歧")
    if "COMMIT" in finals and (c[-1] != "COMMIT" or any("PREPARED" not in r for r in others)):
        raise Violation("COMMIT 缺少协调者持久决定或全员持久 YES")


def state(room, failed):
    nodes = tuple((n.up, tuple(n.log), n.invited, n.pending, tuple(sorted(n.votes.items())))
                  for n in room.nodes.values())
    return failed, nodes, tuple(sorted(room.net))


def copy_room(room):
    child = Room.__new__(Room)
    child.tx, child.members = room.tx, room.members
    child.nodes = {p:Node(n.log.copy(),n.up,n.invited,n.pending,n.votes.copy()) for p,n in room.nodes.items()}
    child.net = room.net.copy()
    child.history = {p:[] for p in child.nodes}
    return child


def choices(room, failed, mutant):
    c = room.nodes["C"]
    packets = {(s,d,k) for _,s,d,k in room.net}
    for s,d,k in sorted(packets):
        if room.nodes[d].up:
            yield f"deliver {s} {d} {k}"
    for p,n in room.nodes.items():
        if failed == "-":
            yield f"crash {p}"
        if not n.up:
            yield f"restart {p}"
    if c.up and c.log[-1] == "BEGIN":
        yield "timeout C"
        yield "decide"
        if mutant and "YES" in c.votes.values() and not all(c.votes.get(p) == "YES" for p in room.members):
            yield "UNSAFE_DECIDE"
    for p in room.members:
        n = room.nodes[p]
        phase = n.log[-1] if n.log else "ACTIVE"
        if c.up and c.log[-1] == "BEGIN" and phase == "ACTIVE" and not n.invited:
            if ("C",p,"PREPARE") not in packets:
                yield f"request {p}"
        if c.up and phase not in ("COMMIT","ABORT"):
            if not n.pending and ("C",p,c.log[-1]) not in packets:
                yield f"tell {p}"
        if not n.up:
            continue
        if phase == "ACTIVE":
            yield f"timeout {p}"
            yield f"vote {p} YES"
            yield f"vote {p} NO"
        if c.log[-1] == "BEGIN" and p not in c.votes:
            v = "YES" if phase == "PREPARED" else "NO"
            if (p,"C",v) not in packets:
                yield f"ballot {p}"
        if n.pending:
            yield f"apply {p}"


def audit_edge(parent, child, description=None):
    logs = {p:n.log for p,n in child.nodes.items()}
    for p,records in logs.items():
        before = parent.nodes[p].log
        if records[:len(before)] != before:
            raise Violation("稳定日志不满足只追加")
    if description is not None:
        writes = {p:records[len(parent.nodes[p].log):] for p,records in logs.items()
                  if len(records) != len(parent.nodes[p].log)}
        claimed = {}
        if "追加 " in description:
            who,_,effect = description.partition(" · ")
            claimed[who] = [effect.rsplit("追加 ",1)[-1]]
        if writes != claimed:
            raise Violation("显示的追加记录与磁盘差分不符")
    if logs["C"] != parent.nodes["C"].log and logs["C"][-1] == "COMMIT":
        if any(parent.nodes["C"].votes.get(p) != "YES" for p in child.members):
            raise Violation("协调者落盘 COMMIT 前未收齐 YES")
    for _,src,_,kind in child.net:
        if kind == "YES" and "PREPARED" not in logs[src]:
            raise Violation("发送 YES 前缺少 PREPARED")
        if kind in ("COMMIT","ABORT") and logs["C"][-1] != kind:
            raise Violation("最终通知早于决定落盘")
    audit(logs)


def search(depth, mutant=False, on_edge=None):
    room = Room("M",["A","B"])
    start = state(room,"-")
    parents = {start:None}
    queue = deque([(room,"-",0,start)])
    layers = Counter()
    closed = Counter()
    edges = 0
    rejected = 0
    maximum = 0
    frontier = 0
    while queue:
        room, failed, level, current = queue.popleft()
        layers[level] += 1
        maximum = max(maximum,level)
        if all(n.log and n.log[-1] == room.nodes["C"].log[-1] for n in room.nodes.values()):
            closed[(failed,room.nodes["C"].log[-1])] += 1
        if level == depth:
            frontier += 1
            continue
        for action in choices(room,failed,mutant):
            nxt = copy_room(room)
            description = None
            if action == "UNSAFE_DECIDE":
                nxt.nodes["C"].log.append("COMMIT")
            else:
                try:
                    description = nxt.step(action)
                except Invalid:
                    if state(nxt,failed) != current:
                        raise Violation("被拒事件修改了协议状态")
                    rejected += 1
                    continue
            edges += 1
            try:
                audit_edge(room,nxt,description)
            except Violation as exc:
                path = [action]
                while parents[current] is not None:
                    current, previous = parents[current]
                    path.append(previous)
                return {"result":"COUNTEREXAMPLE","reason":str(exc),"actions":list(reversed(path)),
                        "logs":{p:n.log for p,n in nxt.nodes.items()},"edges_checked":edges}
            next_fault = action.split()[1] if action.startswith("crash ") else failed
            key = state(nxt,next_fault)
            if on_edge is not None:
                on_edge(current, action, key)
            if key not in parents:
                parents[key] = (current,action)
                queue.append((nxt,next_fault,level+1,key))
    return {"result":"PASS","depth_limit":depth,"max_shortest_distance":maximum,
            "states":len(parents),"transitions_checked":edges,"disabled_attempts":rejected,"states_at_depth_limit":frontier,
            "states_by_shortest_distance":dict(sorted(layers.items())),
            "converged_states_by_crash_and_decision":{f"{p}/{d}":v for (p,d),v in sorted(closed.items())}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="两参与者、至多一次宕机的有界广度优先枚举")
    parser.add_argument("--depth",type=int,default=32)
    parser.add_argument("--mutant",action="store_true",help="注入收到第一张 YES 即提交的错误基线")
    args = parser.parse_args()
    if not 0 <= args.depth <= 64:
        parser.error("深度范围 0–64")
    report = search(args.depth,args.mutant)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(0 if report["result"] == "PASS" else 1)
