"""Reverse reachability on the closed graph explored by check.py."""
import argparse
from collections import defaultdict, deque
import json
from check import search, state
from model import Room

NAMES = ("C","A","B")


def node(key, who):
    return key[1][NAMES.index(who)]


def phase(key, who):
    log = node(key,who)[1]
    return log[-1] if log else "ACTIVE"


def quiet_final(key):
    decision = phase(key,"C")
    return decision in {"COMMIT","ABORT"} and not key[2] and all(
        node(key,p)[0] and phase(key,p) == decision for p in NAMES)


class StateGraph:
    def __init__(self):
        self.prefix = {}
        self.incoming = defaultdict(list)

    def edge(self, source, action, target):
        self.prefix.setdefault(source,None)
        self.prefix.setdefault(target,(source,action))
        self.incoming[target].append((source,action))

    def from_start(self, key):
        path = []
        while self.prefix[key] is not None:
            key,action = self.prefix[key]
            path.append(action)
        return path[::-1]

    def reverse(self, goals, *, permanent=False):
        """One shortest suffix per state, with no new crashes after the cut."""
        queue = deque(goals)
        route = {s:None for s in queue}
        distance = {s:0 for s in queue}
        while queue:
            target = queue.popleft()
            for source,action in self.incoming[target]:
                if source in route or action.startswith("crash ") or (permanent and action == "restart C"):
                    continue
                route[source] = (action,target)
                distance[source] = distance[target]+1
                queue.append(source)
        return route,distance


def suffix(route, key):
    path = []
    while route[key] is not None:
        action,key = route[key]
        path.append(action)
    return path


def analyze(depth=32):
    graph = StateGraph()
    checked = search(depth,on_edge=graph.edge)
    if checked["result"] != "PASS" or checked["states_at_depth_limit"]:
        return {"result":"INCOMPLETE","safety_search":checked}
    keys = list(graph.prefix)
    if len(keys) != checked["states"]:
        raise RuntimeError("恢复图与安全性搜索的状态计数不同")
    goals = [k for k in keys if quiet_final(k)]
    recovered,hops = graph.reverse(goals)
    missing = [k for k in keys if k not in recovered]
    worst = max(hops,key=hops.get)
    recovery = {"can_finish":len(recovered),"without_path":len(missing),"goal_states":len(goals),
                "max_min_steps":hops[worst],"longest_minimum":{"prefix":graph.from_start(worst),
                "suffix":suffix(recovered,worst)}}
    if missing:
        recovery["counterexample_prefix"] = graph.from_start(missing[0])
    offline = {}
    witnesses = {}
    for who in ("A","B"):
        local_goals = [k for k in keys if not node(k,"C")[0] and phase(k,who) in {"COMMIT","ABORT"}]
        can_finish,_ = graph.reverse(local_goals,permanent=True)
        cuts = [k for k in keys if not node(k,"C")[0] and phase(k,who) == "PREPARED"]
        blocked = [k for k in cuts if k not in can_finish]
        reachable = [k for k in cuts if k in can_finish]
        by_log = {}
        for disk in ("BEGIN","ABORT","COMMIT"):
            by_log[disk] = {"blocked":sum(phase(k,"C")==disk for k in blocked),
                            "can_finish_locally":sum(phase(k,"C")==disk for k in reachable)}
        offline[who] = {"examined":len(cuts),"blocked":len(blocked),"can_finish_locally":len(reachable),
                        "by_coordinator_disk":by_log}
        if who != "A":
            continue
        # Same global decision in both demonstrations. Only availability of its notification differs.
        for label,group,route in [("blocked",blocked,recovered),("in_flight",reachable,can_finish)]:
            candidates = [k for k in group if phase(k,"C")=="COMMIT" and not node(k,"A")[3] and k in route]
            if not candidates:
                continue
            k = min(candidates,key=lambda key:len(graph.from_start(key)))
            pre = graph.from_start(k)
            r = Room("M",["A","B"])
            for command in pre:
                r.step(command)
            before = state(r,"C")
            r.step("timeout A")
            if state(r,"C") != before:
                raise RuntimeError("PREPARED 超时改变了协议状态")
            witnesses[label] = {"prefix":pre,"a_disk":r.nodes["A"].log.copy(),
                                "c_disk":r.nodes["C"].log.copy(),"network":[list(m) for m in r.net],
                                "timeout_is_self_loop":True,"suffix":suffix(route,k)}
    return {"result":"COMPLETE","states":len(keys),"transitions":checked["transitions_checked"],
            "recovery":recovery,"permanent_coordinator_failure":offline,"witnesses":witnesses}


def main():
    parser = argparse.ArgumentParser(description="协调者永久离线与可恢复两种条件下的可达性")
    parser.add_argument("--json",action="store_true")
    parser.add_argument("--depth",type=int,default=32)
    args = parser.parse_args()
    if not 0 <= args.depth <= 64:
        parser.error("深度范围 0–64")
    report = analyze(args.depth)
    if args.json or report["result"] == "INCOMPLETE":
        print(json.dumps(report,ensure_ascii=False,indent=2))
    else:
        rec = report["recovery"]
        print(f"允许重启与重试 · {rec['can_finish']}/{report['states']} 个状态存在到一致终局的路径")
        print(f"最短恢复路径最长 {rec['max_min_steps']} 步。终局要求全员在线、决定一致且网络为空。")
        print("\nC 永久离线 · 已准备参与者能否只靠现存消息完成")
        for p,group in report["permanent_coordinator_failure"].items():
            print(f"  {p}  {group['examined']} 个切面中，{group['blocked']} 个无法完成，"
                  f"{group['can_finish_locally']} 个可以完成。")
        for name,w in report["witnesses"].items():
            print(f"\n{'需要恢复 C' if name == 'blocked' else '通知已在途'} · C 磁盘已有 COMMIT，A 只有 PREPARED")
            print("截面网络", w["network"] or "∅")
            print("可行后续", " / ".join(w["suffix"]))
    return 0 if report["result"] == "COMPLETE" and not report["recovery"]["without_path"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
