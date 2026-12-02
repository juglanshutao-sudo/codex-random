"""An inspectable, offline, single-document replicated sequence."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
import hashlib
import json
import re

LOG = "replica-folio/log-v1"
STATE = "replica-folio/state-v1"
LEGACY_VECTOR = "replica-folio/vector-v1"
VECTOR = "replica-folio/vector-v2"
ID = tuple[str, int]
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}\Z")


class Invalid(ValueError):
    """Malformed or conflicting input. The receiving replica is unchanged."""


def name(value):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise Invalid("document and actor names need 1–96 ASCII letters, digits, _ or -; start with a letter or digit")
    return value


def fields(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise Invalid(f"expected fields {', '.join(sorted(keys))}")


def number(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise Invalid(f"expected integer >= {minimum}")
    return value


def identity(raw):
    if not isinstance(raw, list) or len(raw) != 2:
        raise Invalid("expected operation ID [actor, positive sequence]")
    return name(raw[0]), number(raw[1], 1)


def vector(raw):
    if not isinstance(raw, dict):
        raise Invalid("expected a version vector object")
    return {name(actor): number(count, 1) for actor, count in raw.items()}


def scalars(text):
    if not isinstance(text, str) or any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        raise Invalid("expected Unicode scalar text")


@dataclass(frozen=True)
class Op:
    key: ID
    deps: tuple[ID, ...]
    ref: ID | None
    char: str | None

    @classmethod
    def read(cls, raw):
        insert = isinstance(raw, dict) and raw.get("kind") == "insert"
        fields(raw, ("id", "deps", "kind", "after", "char") if insert
               else ("id", "deps", "kind", "target"))
        if not insert and raw["kind"] != "delete":
            raise Invalid("unknown operation kind")
        key = identity(raw["id"])
        deps = vector(raw["deps"])
        if deps.get(key[0], 0) != key[1] - 1:
            raise Invalid(f"{key} needs its immediately previous sequence")
        char = raw.get("char")
        if insert:
            scalars(char)
            if len(char) != 1:
                raise Invalid("insert exactly one Unicode scalar per operation")
        ref_raw = raw["after" if insert else "target"]
        ref = None if insert and ref_raw is None else identity(ref_raw)
        if ref and deps.get(ref[0], 0) < ref[1]:
            raise Invalid(f"{key} references an unobserved operation {ref}")
        return cls(key, tuple(sorted(deps.items())), ref, char)

    def wire(self):
        raw = {"id": list(self.key), "deps": dict(self.deps)}
        if self.char is None:
            return dict(raw, kind="delete", target=list(self.ref))
        return dict(raw, kind="insert", after=list(self.ref) if self.ref else None,
                    char=self.char)

    def needs(self):
        deps = set(self.deps)
        if self.ref:
            deps.add(self.ref)
        return deps


class Replica:
    def __init__(self, doc, actor):
        self.doc = name(doc)
        self.actor = name(actor)
        self._ops = {}
        self._rank = {}
        self._digest = {}
        self._vv = {}
        self._children = defaultdict(list)
        self._removed = set()

    def _integrate(self, op):
        self._rank[op.key] = 1 + max((self._rank[dep] for dep in op.deps), default=0)
        actor, seq = op.key
        previous = self._digest[(actor,seq-1)] if seq > 1 else bytes(32)
        wire = json.dumps(op.wire(),sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
        self._digest[op.key] = hashlib.sha256(previous + wire).digest()
        self._vv[actor] = seq
        if op.char is None:
            self._removed.add(op.ref)
        else:
            self._children[op.ref].append(op.key)

    def _order(self, key):
        return self._rank[key], key

    def nodes(self):
        """Iterate (ID, scalar, is_deleted) in stable rendered order."""
        stack = sorted(self._children.get(None, ()), key=self._order)
        while stack:
            key = stack.pop()
            yield key, self._ops[key].char, key in self._removed
            stack.extend(sorted(self._children.get(key, ()), key=self._order))

    def visible_ids(self):
        return [key for key, _, deleted in self.nodes() if not deleted]

    @property
    def text(self):
        return "".join(ch for _, ch, deleted in self.nodes() if not deleted)

    def receipt(self):
        return {"format": VECTOR, "doc": self.doc, "version": dict(self._vv),
                "prefix": {actor:self._digest[(actor,seq)].hex() for actor,seq in self._vv.items()}}

    def pending(self):
        return [{"id": list(key), "waiting_for": [list(dep) for dep in sorted(op.needs() - self._rank.keys())]}
                for key, op in sorted(self._ops.items()) if key not in self._rank]

    def inspect(self):
        return {"doc": self.doc, "actor": self.actor, "text": self.text,
                "version": dict(self._vv), "pending": self.pending(),
                "nodes": [{"id": list(key), "char": char, "deleted": cut, "time": self._rank[key]}
                          for key, char, cut in self.nodes()]}

    def _begin_edit(self):
        local = self._vv.get(self.actor, 0)
        for key, op in self._ops.items():
            if key in self._rank:
                continue
            if (key[0] == self.actor or
                    any(actor == self.actor and seq > local for actor, seq in op.deps)):
                raise Invalid("local actor has pending history; fill its gaps before editing")

    def _emit(self, ref, char):
        key = self.actor, self._vv.get(self.actor, 0) + 1
        op = Op(key, tuple(sorted(self._vv.items())), ref, char)
        self._ops[key] = op
        self._integrate(op)
        return key

    def insert(self, index, text):
        scalars(text)
        number(index)
        visible = self.visible_ids()
        if index > len(visible):
            raise Invalid("insert index exceeds visible length")
        self._begin_edit()
        anchor = visible[index - 1] if index else None
        for ch in text:
            anchor = self._emit(anchor, ch)

    def delete(self, index, count=1):
        number(index)
        number(count)
        visible = self.visible_ids()
        if index + count > len(visible):
            raise Invalid("delete range exceeds visible length")
        self._begin_edit()
        for target in visible[index:index + count]:
            self._emit(target, None)

    def _envelope(self, raw, tag, key):
        fields(raw, ("format", "doc", key))
        if raw["format"] != tag or raw["doc"] != self.doc:
            raise Invalid("wrong format or document ID")
        return raw[key]

    def export(self, since=None):
        lower = {}
        if since is not None:
            if isinstance(since,dict) and since.get("format") == VECTOR:
                fields(since, ("format","doc","version","prefix"))
                if since["doc"] != self.doc:
                    raise Invalid("wrong document ID")
                lower = vector(since["version"])
                fields(since["prefix"],lower)
                for actor,seq in lower.items():
                    claimed = since["prefix"][actor]
                    if not isinstance(claimed,str) or not re.fullmatch(r'[0-9a-f]{64}',claimed):
                        raise Invalid(f"invalid prefix digest for {actor}/{seq}")
                    known = self._digest.get((actor,seq))
                    if known is not None and claimed != known.hex():
                        raise Invalid(f"conflicting history through {actor}/{seq}; exchange full logs to locate differing IDs")
            else:
                lower = vector(self._envelope(since, LEGACY_VECTOR, "version"))
        return {"format": LOG, "doc": self.doc,
                "ops": [op.wire() for key, op in sorted(self._ops.items())
                        if key[1] > lower.get(key[0], 0)]}

    def receive(self, packet):
        """Atomically merge a log, keeping unresolved operations across restarts."""
        incoming = self._envelope(packet, LOG, "ops")
        if not isinstance(incoming, list):
            raise Invalid("ops must be an array")
        additions = {}
        for raw in incoming:
            op = Op.read(raw)
            old = additions.get(op.key) or self._ops.get(op.key)
            if old is None:
                additions[op.key] = op
            elif old != op:
                raise Invalid(f"conflicting operation ID {op.key}")
        if not additions:
            return
        # Preflight the whole append before changing state. A topologically
        # ordered packet cannot affect integrated dependencies retroactively.
        if len(self._rank) == len(self._ops):
            available = set()
            for op in additions.values():
                if not all(dep in self._rank or dep in available for dep in op.needs()):
                    break
                if op.ref and (additions.get(op.ref) or self._ops[op.ref]).char is None:
                    raise Invalid(f"{op.key} uses a deletion as a character")
                available.add(op.key)
            else:
                self._ops.update(additions)
                for op in additions.values():
                    self._integrate(op)
                return
        union = self._ops | additions
        # Traverse known dependency edges even for blocked nodes, so a closed
        # cycle is rejected independently of unrelated missing dependencies.
        children = defaultdict(list)
        counts = {}
        ready = deque()
        for key, op in union.items():
            if op.ref in union and union[op.ref].char is None:
                raise Invalid(f"{key} uses a deletion as a character")
            present = op.needs() & union.keys()
            counts[key] = len(present)
            if not present:
                ready.append(key)
            for dep in present:
                children[dep].append(key)

        candidate = Replica(self.doc, self.actor)
        candidate._ops = union
        processed = 0
        while ready:
            key = ready.popleft()
            op = union[key]
            if all(dep in candidate._rank for dep in op.needs()):
                candidate._integrate(op)
            processed += 1
            for child in children[key]:
                counts[child] -= 1
                if counts[child] == 0:
                    ready.append(child)
        if processed < len(union):
            raise Invalid("cyclic causal dependencies")
        self.__dict__.update(candidate.__dict__)

    def receive_many(self, packets):
        """Merge several log envelopes as one transaction, in any delivery order."""
        operations = []
        for packet in packets:
            ops = self._envelope(packet, LOG, "ops")
            if not isinstance(ops, list):
                raise Invalid("ops must be an array")
            operations.extend(ops)
        self.receive({"format":LOG,"doc":self.doc,"ops":operations})

    def snapshot(self):
        return {"format": STATE, "actor": self.actor, "log": self.export()}

    @classmethod
    def restore(cls, raw):
        fields(raw, ("format", "actor", "log"))
        if raw["format"] != STATE or not isinstance(raw["log"], dict):
            raise Invalid("wrong snapshot format")
        replica = cls(raw["log"].get("doc"), raw["actor"])
        replica.receive(raw["log"])
        return replica

    def fork(self, actor):
        name(actor)
        used = {self.actor}
        for op in self._ops.values():
            used.add(op.key[0])
            used.update(dep[0] for dep in op.deps)
        if actor in used:
            raise Invalid("choose a fresh actor ID for this fork")
        other = Replica(self.doc, actor)
        other.receive(self.export())
        return other
