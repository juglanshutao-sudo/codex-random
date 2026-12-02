"""A deterministic fixed-membership causal multicast receiver."""

from dataclasses import dataclass, field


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
        if self.missing(node, msg):
            node.held[msg.id] = msg
            return "buffered", []
        self._deliver(node, msg)
        delivered = [msg.id]
        while True:
            released = next((m for m in node.held.values()
                             if not self.missing(node, m)), None)
            if released is None:
                break
            del node.held[released.id]
            self._deliver(node, released)
            delivered.append(released.id)
        return "delivered", delivered
