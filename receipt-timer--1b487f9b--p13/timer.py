#!/usr/bin/env python3
"""纯本地、确定性累计回执与重传计时器。外部时间单位均为毫秒。"""
import argparse
import csv
import heapq
import io
import json
import sys
from fractions import Fraction
from pathlib import Path

POLICIES = ("rfc6298", "fixed", "ambiguous")
PRIORITY = {"data": 0, "ack": 1, "timeout": 2, "send": 3}
LIMIT = 3_600_000


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} 必须为 {low}–{high} 的整数")
    return value


def keys(obj, required, optional=()):
    if not isinstance(obj, dict) or set(obj) - set(required) - set(optional) or set(required) - set(obj):
        raise ValueError(f"字段不符，必填 {', '.join(required)}，可选 {', '.join(optional)}")


def validate(doc):
    keys(doc, ("end_ms", "events"), ("name", "granularity_ms", "routes"))
    end = integer(doc["end_ms"], 0, LIMIT, "end_ms")
    integer(doc.get("granularity_ms", 1), 1, 1000, "granularity_ms")
    if "name" in doc and not isinstance(doc["name"], str):
        raise ValueError("name 应为文本")
    events = doc["events"]
    if not isinstance(events, list) or len(events) > 4096:
        raise ValueError("events 需要最多 4096 行")
    # 先按公开时间顺序验证。相同时间的新发送在 ACK 之后发生。
    tuples = []
    for i, e in enumerate(events, 1):
        if not isinstance(e, list) or len(e) != 3 or e[1] not in ("send", "ack"):
            raise ValueError(f"事件 {i} 需要 [毫秒, send/ack, 段号]")
        t = integer(e[0], 0, end, f"事件 {i} 时间")
        n = integer(e[2], int(e[1] == "send"), 512, f"事件 {i} 段号")
        tuples.append((t, PRIORITY[e[1]], i, e[1], n))
    highest = 0
    for _, _, i, kind, n in sorted(tuples):
        if kind == "send":
            if n != highest + 1:
                raise ValueError(f"事件 {i} 原发段必须连续，应为 {highest + 1}")
            highest = n
        elif n > highest:
            raise ValueError(f"事件 {i} 确认了尚未发送的段 {n}")
    if "routes" in doc:
        routes = doc["routes"]
        if any(e[1] == "ack" for e in events):
            raise ValueError("routes 模式的 ACK 由接收端生成")
        if not isinstance(routes, dict) or set(routes) != {str(i) for i in range(1, highest + 1)}:
            raise ValueError("routes 需要为每个段号指定一条路径")
        for seq, attempts in routes.items():
            if not isinstance(attempts, list) or not 1 <= len(attempts) <= 128:
                raise ValueError(f"路径 {seq} 需要 1–128 个尝试")
            for path in attempts:
                if path is None:
                    continue
                if not isinstance(path, list) or len(path) != 2:
                    raise ValueError("路径项应为 null 或 [去程毫秒, 回程毫秒或 null]")
                integer(path[0], 1, LIMIT, "去程")
                if path[1] is not None:
                    integer(path[1], 1, LIMIT, "回程")
    return doc


def exact(x):
    if x is None:
        return None
    return str(x)


class Simulation:
    def __init__(self, doc, policy):
        self.doc = validate(doc)
        if policy not in POLICIES:
            raise ValueError("未知策略")
        self.policy = policy
        self.g = doc.get("granularity_ms", 1)
        self.s = self.v = None
        self.rto = 1000
        self.acked = self.high = self.generation = self.order = 0
        self.now = self.busy = self.retx = self.known_received = 0
        self.deadline = None
        self.h = []
        self.sent = {}
        self.received = set()
        self.prefix = 0
        self.trace = []
        self.routes = doc.get("routes")
        for t, k, n in doc["events"]:
            self.push(t, k, n)

    def push(self, t, kind, payload):
        self.order += 1
        heapq.heappush(self.h, (t, PRIORITY[kind], self.order, kind, payload))

    def arm(self):
        self.generation += 1
        self.deadline = self.now + self.rto
        self.push(self.deadline, "timeout", self.generation)

    def transmit(self, n):
        if n in self.sent:
            first, _, count = self.sent[n]
            self.retx += 1
            self.known_received += int(n in self.received)
        else:
            first, count = self.now, 0
        self.sent[n] = first, self.now, count + 1
        if self.routes is not None:
            ways = self.routes[str(n)]
            path = ways[min(count, len(ways) - 1)]
            if path is not None:
                self.push(self.now + path[0], "data", (n, count + 1, path[1]))

    def sample(self, r):
        r = Fraction(r)
        if self.s is None:
            self.s, self.v = r, r / 2
        else:
            self.v = (3 * self.v + abs(self.s - r)) / 4
            self.s = (7 * self.s + r) / 8
        raw = self.s + max(self.g, 4 * self.v)
        # 单次向上到毫秒，保持估计器精度；本模型的毫秒调度器独立于 G。
        duration = -(-raw.numerator // raw.denominator)
        self.rto = 1000 if self.policy == "fixed" else min(60000, max(1000, duration))

    def run(self):
        while self.h and self.h[0][0] <= self.doc["end_ms"]:
            t, _, _, kind, item = heapq.heappop(self.h)
            if kind == "timeout" and (self.deadline != t or item != self.generation):
                continue
            self.busy += (t - self.now) * (self.high > self.acked)
            self.now = t
            origin_seq = origin_attempt = None
            if kind == "ack" and isinstance(item, tuple):
                item, origin_seq, origin_attempt = item
            row = {"t_ms": t, "event": kind, "seq": item, "reason": None,
                   "sample_seq": None, "sample_ms": None, "attempt": None, "resent_in_ack": [],
                   "origin_seq": origin_seq, "origin_attempt": origin_attempt}
            if kind == "send":
                self.high = item
                self.transmit(item)
                row["reason"], row["attempt"] = "new-data", 1
                if self.deadline is None:
                    self.arm()
            elif kind == "data":
                n, attempt, back = item
                row.update(origin_seq=n, origin_attempt=attempt)
                row["seq"] = n
                row["reason"] = "receiver-duplicate" if n in self.received else "receiver-new"
                self.received.add(n)
                while self.prefix + 1 in self.received:
                    self.prefix += 1
                if back is not None:
                    self.push(t + back, "ack", (self.prefix, n, attempt))
            elif kind == "timeout":
                n = self.acked + 1
                self.transmit(n)
                row.update(seq=n, reason="oldest-unacked", attempt=self.sent[n][2])
                self.rto = 1000 if self.policy == "fixed" else min(60000, 2 * self.rto)
                self.arm()
            elif item <= self.acked:
                row["reason"] = "duplicate" if item == self.acked else "stale-ack"
            else:
                resent = [n for n in range(self.acked + 1, item + 1) if self.sent[n][2] > 1]
                row["resent_in_ack"] = resent
                self.acked = item
                if resent and self.policy != "ambiguous":
                    row["reason"] = "karn-ambiguous"
                else:
                    n = resent[-1] if resent else item
                    r = t - self.sent[n][1]
                    row.update(sample_seq=n, sample_ms=r,
                               reason="unsafe-last-transmission" if resent else "sample")
                    self.sample(r)
                if item == self.high:
                    self.generation += 1
                    self.deadline = None
                else:
                    self.arm()
            row.update(acked=self.acked, oldest=self.acked + 1 if self.high > self.acked else None,
                       high=self.high, srtt_ms=exact(self.s), rttvar_ms=exact(self.v),
                       rto_ms=self.rto, deadline_ms=self.deadline, generation=self.generation)
            self.trace.append(row)
        self.busy += (self.doc["end_ms"] - self.now) * (self.high > self.acked)
        summary = dict(policy=self.policy, end_ms=self.doc["end_ms"], sent=self.high,
                       acked=self.acked, pending=self.high - self.acked, retransmissions=self.retx,
                       retransmitted_after_received=(None if self.routes is None else self.known_received),
                       outstanding_ms=self.busy,
                       last_progress_ms=next((r["t_ms"] for r in reversed(self.trace)
                                              if r["event"] == "ack" and r["reason"] not in ("stale-ack", "duplicate")), None))
        return dict(summary=summary, trace=self.trace)


def table(result):
    lines = ["时刻ms  事件     段   判读                         样本ms   SRTT      RTTVAR    RTO  期限    代   在途段       采样段    本次确认中的重传段"]
    for r in result["trace"]:
        def f(k):
            return "—" if r[k] is None else str(r[k])
        window = "—" if r["oldest"] is None else f"{r['oldest']}..{r['high']}"
        resent = ",".join(map(str, r["resent_in_ack"])) or "—"
        lines.append(f"{r['t_ms']:6}  {r['event']:<7} {r['seq']:3}  {r['reason']:<26} {f('sample_ms'):>6}   {f('srtt_ms'):>8} {f('rttvar_ms'):>8} {r['rto_ms']:6} {f('deadline_ms'):>6} {r['generation']:3}   {window:<10} {f('sample_seq'):<7} {resent}")
    lines.append(json.dumps(result["summary"], ensure_ascii=False))
    return "\n".join(lines) + "\n"


def render(result, fmt):
    if fmt == "table":
        return table(result)
    if fmt == "json":
        return json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    buf = io.StringIO(newline="")
    fields = ("t_ms event seq reason sample_seq sample_ms attempt acked oldest high srtt_ms "
              "rttvar_ms rto_ms deadline_ms generation resent_in_ack origin_seq origin_attempt").split()
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(result["trace"])
    return buf.getvalue()


def contrast(doc, left, right):
    """Compare sender decisions, then trace a differing copy to its own replies."""
    if left == right:
        raise ValueError("请选择两个不同的策略")
    results = [Simulation(doc, name).run() for name in (left, right)]
    traces = [result["trace"] for result in results]
    decisions = [[(r["t_ms"], r["seq"], r["attempt"]) for r in trace
                  if r["event"] == "timeout"] for trace in traces]
    shared = 0
    while shared < min(map(len,decisions)) and decisions[0][shared] == decisions[1][shared]:
        shared += 1
    states = ["t_ms","event","seq","rto_ms","deadline_ms","reason"]
    divergence = None
    for index in range(max(map(len,traces))):
        pair = [{k: trace[index][k] for k in states} if index < len(trace) else None
                for trace in traces]
        if pair[0] != pair[1]:
            divergence = pair
            break
    paths = []
    for policy, result, sends in zip((left,right),results,decisions):
        entry = {"policy":policy, "first_different_retransmit":None, "observations":[]}
        if shared < len(sends):
            t, seq, attempt = sends[shared]
            entry["first_different_retransmit"] = dict(t_ms=t,seq=seq,attempt=attempt)
            entry["observations"] = [
                {k:r[k] for k in ("t_ms","event","seq","reason","origin_seq","origin_attempt")}
                for r in result["trace"] if r["origin_seq"] == seq and r["origin_attempt"] == attempt]
        paths.append(entry)
    return dict(policies=[left,right], first_event_or_timer_difference=divergence,
                common_retransmit_prefix=shared, route_provenance="routes" in doc, paths=paths)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("script", type=Path, help="本地 JSON 事件脚本")
    p.add_argument("--policy", choices=POLICIES, default="rfc6298")
    p.add_argument("--format", choices=("table", "json", "csv"), default="table")
    p.add_argument("--output", type=Path)
    comparison = p.add_mutually_exclusive_group()
    comparison.add_argument("--contrast", nargs=2, choices=POLICIES, help="追踪两个策略首个不同重发与同一副本的到达和回执")
    comparison.add_argument("--compare", action="store_true", help="以 JSON 汇总三个策略")
    a = p.parse_args()
    try:
        d = json.loads(a.script.read_text(encoding="utf-8"))
        if a.contrast:
            data = json.dumps(contrast(d, *a.contrast),ensure_ascii=False,indent=2) + "\n"
        elif a.compare:
            data = json.dumps([Simulation(d, mode).run()["summary"] for mode in POLICIES],
                              ensure_ascii=False, indent=2) + "\n"
        else:
            data = render(Simulation(d, a.policy).run(), a.format)
        if a.output:
            a.output.write_text(data, encoding="utf-8")
        else:
            sys.stdout.write(data)
    except (ValueError, OSError) as ex:
        p.exit(2, f"输入/输出错误：{ex}\n")


if __name__ == "__main__":
    main()
