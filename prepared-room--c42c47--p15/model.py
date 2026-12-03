"""Deterministic single-transaction 2PC. One user command is one crash cut."""
from dataclasses import dataclass, field
import re


class Invalid(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


FINAL = {"COMMIT", "ABORT"}
ID = re.compile(r"[A-Za-z0-9_-]{1,40}\Z")


@dataclass
class Node:
    log: list = field(default_factory=list)
    up: bool = True
    invited: bool = False
    pending: str = ""
    votes: dict = field(default_factory=dict)

    @property
    def phase(self):
        return self.log[-1] if self.log else "ACTIVE"

    def clear(self):
        self.invited = False
        self.pending = ""
        self.votes.clear()


class Room:
    def __init__(self, tx, members):
        require(isinstance(tx, str) and ID.fullmatch(tx), "事务编号须为 1–40 个字母、数字、_ 或 -")
        require(2 <= len(members) <= 3 and all(isinstance(p,str) and ID.fullmatch(p) for p in members),
                "须有 2–3 名参与者，节点名格式同事务名")
        require(len(set(members)) == len(members) and "C" not in members, "节点重复或与协调者 C 重名")
        self.tx = tx
        self.members = tuple(members)
        self.nodes = {"C": Node(["BEGIN"]), **{p: Node() for p in members}}
        self.net = []
        self.history = {name: [] for name in self.nodes}

    def node(self, name, *, participant=False, online=True):
        require(name in self.nodes and (not participant or name != "C"), f"未知或不适用的节点 {name}")
        n = self.nodes[name]
        require(not online or n.up, f"{name} 当前宕机，消息仍在网络中")
        return n

    def observed(self, who, message):
        self.history[who].append(message)
        return f"{who} · {message}"

    def send(self, src, dst, kind):
        self.net.append((self.tx, src, dst, kind))
        return self.observed(src, f"发 {kind} → {dst}")

    def local(self, who):
        n = self.node(who, online=False)
        return {"online": n.up, "log": list(n.log), "invited": n.invited, "pending": n.pending,
                "votes": dict(n.votes), "history": list(self.history[who])}

    def snapshot(self):
        return {"transaction": self.tx, "members": list(self.members),
                "nodes": {p: self.local(p) for p in self.nodes}, "network": [list(m) for m in self.net]}

    def step(self, command):
        require(isinstance(command,str), "事件须为命令文本")
        words = command.split()
        require(words, "空事件")
        op, *args = words
        argc = {"request":1, "vote":2, "ballot":1, "decide":0, "tell":1, "query":1,
                "deliver":(3,4), "apply":1, "timeout":1, "crash":1, "restart":1,
                "old":4, "mark":1}
        require(op in argc, f"未知事件 {op}")
        count = argc[op]
        require(len(args) in (count if isinstance(count,tuple) else (count,)), f"{op} 参数数目错误")
        if op == "mark":
            return f"观察点 {args[0]}"
        if op == "deliver":
            return self.deliver(*args)
        if op == "old":
            tx, src, dst, kind = args
            require(ID.fullmatch(tx) and tx != self.tx, "旧包必须属于另一事务")
            self.node(src, online=False)
            self.node(dst, online=False)
            require(kind in {"PREPARE","YES","NO","COMMIT","ABORT","QUERY"}, "旧包类型错误")
            self.net.append((tx,src,dst,kind))
            return f"另一事务 {tx} 的延迟包进入网络"
        if op == "decide":
            c = self.node("C")
            require(c.phase == "BEGIN", "决定已经落盘")
            if "NO" in c.votes.values():
                final = "ABORT"
            else:
                require(all(c.votes.get(p) == "YES" for p in self.members), "仍缺持久投票发出的 YES")
                final = "COMMIT"
            c.log.append(final)
            return self.observed("C", f"追加 {final}")
        p = args[0]
        if op in ("crash","restart"):
            n = self.node(p, online=False)
            require(n.up == (op == "crash"), f"{p} 在线状态与 {op} 不符")
            n.clear()
            n.up = op == "restart"
            if not n.up:
                return self.observed(p, "宕机，易失内存清空")
            if n.phase in {"ACTIVE","BEGIN"}:
                n.log.append("ABORT")
                return self.observed(p, "重启，回放无承诺记录，追加 ABORT")
            return self.observed(p, f"重启，回放 {n.phase}")
        if op in ("request","tell"):
            self.node(p, participant=True, online=False)
            c = self.node("C")
            if op == "request":
                require(c.phase == "BEGIN", "已决定，无需请求投票")
                return self.send("C",p,"PREPARE")
            require(c.phase in FINAL, "协调者尚无持久决定")
            return self.send("C",p,c.phase)
        n = self.node(p, participant=op != "timeout")
        if op == "vote":
            v = args[1]
            require(v in ("YES","NO") and n.invited and n.phase == "ACTIVE" and not n.pending,
                    "须已收 PREPARE、尚未投票且没有收到决定")
            n.log.append("PREPARED" if v == "YES" else "ABORT")
            return self.observed(p, f"追加 {n.phase}")
        if op == "ballot":
            require(n.phase in ("PREPARED","ABORT"), "发票须有 PREPARED 或 ABORT 记录")
            return self.send(p,"C","YES" if n.phase == "PREPARED" else "NO")
        if op == "query":
            require(n.phase == "PREPARED", "只有已准备的节点需要询问决定")
            return self.send(p,"C","QUERY")
        if op == "timeout":
            if n.pending:
                return self.observed(p, f"超时，已收 {n.pending}，等待 apply 落盘")
            if n.phase in ("ACTIVE","BEGIN"):
                n.log.append("ABORT")
                return self.observed(p, "超时，追加 ABORT")
            return self.observed(p, f"超时，保留 {n.phase}")
        if op == "apply" and not n.pending and n.phase in FINAL:
            return self.observed(p, f"幂等吸收已有决定 {n.phase}")
        require(op == "apply" and n.pending in FINAL, "没有待落盘的决定")
        final = n.pending
        require(final == "ABORT" or n.phase == "PREPARED", "COMMIT 须有本地 PREPARED")
        require(n.phase not in FINAL or n.phase == final, "终局冲突")
        n.pending = ""
        if n.phase == final:
            return self.observed(p, f"吸收已有决定 {final}")
        n.log.append(final)
        return self.observed(p, f"追加 {final}")

    def deliver(self, src, dst, kind, tx=None):
        self.node(src, online=False)
        n = self.node(dst)
        ident = self.tx if tx is None else tx
        packet = (ident,src,dst,kind)
        require(packet in self.net, f"网络中没有 {packet}")
        if ident == self.tx:
            if kind == "PREPARE" and n.phase == "ACTIVE":
                n.invited = True
            elif kind in ("YES","NO") and n.phase == "BEGIN":
                n.votes[src] = kind
            elif kind in FINAL:
                require(n.phase not in FINAL or n.phase == kind, "收到了与持久决定冲突的消息")
                require(kind != "COMMIT" or n.phase in ("PREPARED","COMMIT"), "未准备却收到 COMMIT")
                if n.phase not in FINAL:
                    n.pending = kind
        self.net.remove(packet)
        if ident != self.tx:
            return self.observed(dst, f"忽略另一事务 {ident} 的 {kind}")
        return self.observed(dst, f"收 {kind} ← {src}")
