"""A deterministic fixed-membership causal multicast receiver."""

from dataclasses import dataclass, field
import heapq


@dataclass(frozen=True)
class Message:
    sender: str
    serial: int
    text: str
    stamp: tuple[int, ...]

    @property
    def id(self):
        return f"{self.sender}:{self.serial}"


@dataclass
class Replica:
    clock: list[int]
    log: list[str] = field(default_factory=list)
    held: dict[str, Message] = field(default_factory=dict)
    # An arrival only wakes messages waiting for this exact origin and serial.
    waiting: dict[tuple[str, int], list[str]] = field(default_factory=dict)
    remaining: dict[str, int] = field(default_factory=dict)
    arrival_order: dict[str, int] = field(default_factory=dict)
    next_order: int = 0
    wakeups: int = 0


class Broadcast:
    def __init__(self, names):
        self.names = tuple(names)
        self.index = {name: i for i, name in enumerate(names)}
        self.nodes = {name: Replica([0] * len(names)) for name in names}
        self.messages = {}

    def post(self, sender, text):
        replica = self.nodes[sender]
        i = self.index[sender]
        stamp = replica.clock.copy()
        stamp[i] += 1
        msg = Message(sender, stamp[i], text, tuple(stamp))
        self.messages[msg.id] = msg
        self._deliver(replica, msg)
        return msg

    def missing(self, node, msg):
        """Inclusive missing sequence ranges grouped by origin."""
        missing = {}
        for i, origin in enumerate(self.names):
            required = msg.stamp[i] - (origin == msg.sender)
            have = node.clock[i]
            if have < required:
                missing[origin] = [have + 1, required]
        return missing

    def _deliver(self, node, msg):
        node.clock[self.index[msg.sender]] += 1
        node.log.append(msg.id)

    def receive(self, receiver, msg):
        node = self.nodes[receiver]
        if msg.serial <= node.clock[self.index[msg.sender]]:
            return "duplicate-delivered", []
        if msg.id in node.held:
            return "duplicate-buffered", []
        missing = self.missing(node, msg)
        if missing:
            node.held[msg.id] = msg
            node.remaining[msg.id] = len(missing)
            node.arrival_order[msg.id] = node.next_order
            node.next_order += 1
            for origin, (_, required) in missing.items():
                node.waiting.setdefault((origin, required), []).append(msg.id)
            return "buffered", []

        ready = []
        delivered = []
        current = msg
        while True:
            self._deliver(node, current)
            delivered.append(current.id)
            for mid in node.waiting.pop((current.sender, current.serial), ()):
                node.wakeups += 1
                node.remaining[mid] -= 1
                if node.remaining[mid] == 0:
                    del node.remaining[mid]
                    heapq.heappush(ready, (node.arrival_order.pop(mid), mid))
            if not ready:
                return "delivered", delivered
            _, mid = heapq.heappop(ready)
            current = node.held.pop(mid)
