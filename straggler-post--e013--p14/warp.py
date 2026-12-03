"""Single-thread interleaving of logical processes and a reorderable network."""
from dataclasses import dataclass, field
from math import inf
import json
import random

from model import Event, ModelError, serial


@dataclass(frozen=True)
class Packet:
    event: Event
    token: int

    @property
    def key(self):
        return (self.event.time, self.event.identity, self.token)


@dataclass
class Record:
    packet: Packet
    before: int
    after: int
    child: Packet | None


@dataclass
class Process:
    state: int
    ready: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    negatives: dict = field(default_factory=dict)


class Engine:
    def __init__(self, model):
        self.model = model
        self.lps = {k: Process(v) for k, v in model.initial.items()}
        self.wire = []
        self.next_token = 0
        self.trace = []
        self.commits = []
        self.gvt = 0
        self.steps = 0
        for e in model.roots:
            self.positive(e)

    def log(self, action, packet=None, **data):
        if packet is not None:
            e = packet.event
            data.update(t=e.time, id=e.identity, lp=e.lp, token=packet.token)
        self.trace.append(dict(step=self.steps, action=action, **data))

    def positive(self, event):
        self.next_token += 1
        packet = Packet(event, self.next_token)
        self.wire.append(("+", packet))
        self.log("send+", packet, value=event.value)
        return packet

    def rewind(self, lp, at, cancel=None):
        # A snapshot is the state immediately before this particular execution.
        while lp.history and lp.history[-1].packet.key >= at:
            r = lp.history.pop()
            lp.state = r.before
            self.log("undo", r.packet, restored=r.before, canceled=r.packet.token == cancel)
            if r.packet.token != cancel:
                lp.ready[r.packet.token] = r.packet
            if r.child:
                self.wire.append(("-", r.child))
                self.log("send-", r.child, cause_token=r.packet.token)

    def deliver(self, index):
        sign, p = self.wire.pop(index)
        lp = self.lps[p.event.lp]
        self.log("deliver" + sign, p)
        if sign == "+":
            if p.token in lp.negatives:
                del lp.negatives[p.token]
                self.log("annihilate", p, location="anti-first")
            else:
                lp.ready[p.token] = p
        elif p.token in lp.ready:
            del lp.ready[p.token]
            self.log("annihilate", p, location="ready")
        elif any(r.packet.token == p.token for r in lp.history):
            self.rewind(lp, p.key, cancel=p.token)
        else:
            lp.negatives[p.token] = p
            self.log("hold-", p)

    def run(self, name):
        lp = self.lps[name]
        if not lp.ready:
            raise ModelError(f"no runnable event on {name}")
        p = min(lp.ready.values(), key=lambda p: p.key)
        del lp.ready[p.token]
        self.rewind(lp, p.key)
        before = lp.state
        lp.state, child_event = self.model.forward(p.event, before)
        self.log("execute", p, before=before, after=lp.state, value=p.event.value)
        child = self.positive(child_event) if child_event else None
        lp.history.append(Record(p, before, lp.state, child))

    def collect(self):
        # Atomic cut between actions. No active event. A passive LP's next
        # possible work comes from its inbox or the network.
        frontiers = {
            "wire": min((p.event.time for _, p in self.wire), default=inf),
            "ready": min((p.event.time for lp in self.lps.values() for p in lp.ready.values()), default=inf),
            "anti_wait": min((p.event.time for lp in self.lps.values() for p in lp.negatives.values()), default=inf),
        }
        bound = min(frontiers.values())
        assert bound >= self.gvt, "virtual time regressed"
        self.gvt = bound
        released = []
        for lp in self.lps.values():
            n = 0
            for r in lp.history:
                if r.packet.event.time >= bound:
                    break
                released.append(r.packet.event.row(r.before, r.after))
                n += 1
            del lp.history[:n]
        released.sort(key=lambda e: (e["t"], e["id"]))
        self.commits.extend(released)
        self.log("gvt", frontier={k: (None if v == inf else v) for k, v in frontiers.items()},
                 bound=None if bound == inf else bound, committed=[r["id"] for r in released],
                 history_left=sum(len(lp.history) for lp in self.lps.values()))

    def script_step(self, cmd):
        if cmd == ["gvt"]:
            self.collect()
            return
        if not isinstance(cmd, list) or len(cmd) != 2 or not isinstance(cmd[1], str):
            raise ModelError(f"bad schedule command: {cmd!r}")
        op, arg = cmd
        if op == "run" and arg in self.lps:
            self.run(arg)
        elif op == "deliver" and arg[:1] in ("+", "-") and arg:
            for i, (sign, p) in enumerate(self.wire):
                if arg in (sign + p.event.identity, f"{sign}{p.event.identity}#{p.token}"):
                    self.deliver(i)
                    return
            raise ModelError(f"message is not in flight: {arg}")
        else:
            raise ModelError(f"bad schedule command: {cmd!r}")

    def finish(self, script, seed=None, limit=100000):
        if not isinstance(script, list):
            raise ModelError("schedule must be a JSON array")
        rng = random.Random(seed)
        def step():
            if self.steps >= limit:
                raise ModelError(f"step limit {limit} reached")
            self.steps += 1
        for index, cmd in enumerate(script, start=1):
            try:
                step()
                self.script_step(cmd)
            except ModelError as error:
                versions = [f"{sign}{p.event.identity}#{p.token}" for sign, p in self.wire]
                command = json.dumps(cmd, ensure_ascii=False)
                raise ModelError(f"脚本第 {index} 项 {command}：{error}；在途 {versions}") from error
        while True:
            actions = [("deliver", i) for i in range(len(self.wire))]
            actions += [("run", k) for k, lp in self.lps.items() if lp.ready]
            if not actions:
                break
            if self.steps >= limit:
                raise ModelError(f"自动排空已用尽步数预算 {limit} (step limit {limit} reached)")
            step()
            op, arg = actions[0] if seed is None else rng.choice(actions)
            self.deliver(arg) if op == "deliver" else self.run(arg)
            if self.steps % 5 == 0:
                self.collect()
        if any(lp.negatives for lp in self.lps.values()):
            raise AssertionError("unpaired anti-message at quiescence")
        self.collect()
        actual = {"state": {k: lp.state for k, lp in self.lps.items()}, "events": self.commits}
        expected = serial(self.model)
        return {"match": actual == expected, "optimistic": actual, "serial": expected, "trace": self.trace}
