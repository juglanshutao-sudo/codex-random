"""Parse and validate the documented Region Step control profile."""
from dataclasses import dataclass, field
import re
from xml.parsers import expat


NS = "http://www.w3.org/2005/07/scxml"
ID = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*\Z")
EVENT = re.compile(r"[\w:-]+(?:\.[\w:-]+)*\Z")
CHILDREN = {
    "scxml": {"state", "parallel", "final"},
    "state": {"state", "parallel", "final", "transition", "initial", "onentry", "onexit"},
    "parallel": {"state", "parallel", "transition", "onentry", "onexit"},
    "final": {"onentry", "onexit"},
    "initial": {"transition"}, "onentry": {"raise"}, "onexit": {"raise"},
    "transition": {"raise"}, "raise": set(),
}
ATTRS = {
    "scxml": {"version", "name", "initial", "datamodel"}, "state": {"id", "initial"},
    "parallel": {"id"}, "final": {"id"}, "initial": set(), "onentry": set(), "onexit": set(),
    "transition": {"event", "type", "target"}, "raise": {"event"},
}


class ModelError(ValueError):
    pass


@dataclass(eq=False)
class Node:
    tag: str
    attrs: dict
    line: int
    column: int
    order: int
    children: list = field(default_factory=list)

    def fail(self, reason):
        raise ModelError(f"{self.line}:{self.column} <{self.tag}>: {reason}")


@dataclass(eq=False)
class State:
    key: str
    node: Node
    parent: object
    children: list = field(default_factory=list)
    transitions: list = field(default_factory=list)
    entry: list = field(default_factory=list)
    exit: list = field(default_factory=list)
    initial: object = None
    initial_actions: list = field(default_factory=list)

    @property
    def kind(self):
        return self.node.tag

    def ancestors(self):
        parent = self.parent
        while parent is not None:
            yield parent
            parent = parent.parent

    def below(self, ancestor):
        return ancestor in self.ancestors()


@dataclass(eq=False)
class Transition:
    source: State
    node: Node
    events: tuple
    targets: tuple = ()

    @property
    def key(self):
        return f"{self.source.key}/t{self.source.transitions.index(self) + 1}"

    def matches(self, event):
        if event is None:
            return not self.events
        return any(p == "*" or p == event or event.startswith(p + ".") for p in self.events)


def valid_descriptor(value):
    if value == "*":
        return value
    prefix = value.removesuffix(".*") if value.endswith(".*") else value.removesuffix(".")
    if not EVENT.fullmatch(prefix):
        raise ValueError(f"invalid event descriptor {value!r}")
    return prefix


def parse_nodes(data):
    parser = expat.ParserCreate(namespace_separator=" ")
    stack = []
    nodes = []

    def fail(message):
        raise ModelError(f"{parser.CurrentLineNumber}:{parser.CurrentColumnNumber + 1}: {message}")

    def start(expanded, attrs):
        uri, _, tag = expanded.rpartition(" ")
        if uri != NS:
            fail(f"<{tag}> requires the SCXML namespace")
        if tag not in CHILDREN:
            fail(f"unsupported element <{tag}>")
        if (not stack and tag != "scxml") or (stack and tag not in CHILDREN[stack[-1].tag]):
            fail(f"<{tag}> is invalid inside " + (stack[-1].tag if stack else "document"))
        if len(stack) >= 64:
            fail("XML nesting exceeds 64")
        n = Node(tag, attrs, parser.CurrentLineNumber, parser.CurrentColumnNumber + 1, len(nodes))
        unknown = sorted(attrs.keys() - ATTRS[tag])
        if unknown:
            n.fail(f"unsupported attribute {unknown[0]!r}")
        if stack:
            stack[-1].children.append(n)
        nodes.append(n)
        stack.append(n)

    def content(value):
        if value.strip():
            fail("unexpected text in control model")

    parser.StartElementHandler = start
    parser.EndElementHandler = lambda name: stack.pop()
    parser.CharacterDataHandler = content
    parser.StartDoctypeDeclHandler = lambda *args: fail("DOCTYPE is outside the control profile")
    try:
        parser.Parse(data, True)
    except expat.ExpatError as e:
        raise ModelError(f"{e.lineno}:{e.offset + 1}: malformed XML ({expat.ErrorString(e.code)})") from e
    return nodes[0]


def parse_model(data):
    node = parse_nodes(data)
    if node.attrs.get("version") != "1.0":
        node.fail('version="1.0" is required')
    if node.attrs.get("datamodel", "null") != "null":
        node.fail("only the null datamodel is supported")
    states = {}
    initials = []
    transitions = []

    def actions(container):
        for child in container.children:
            if not EVENT.fullmatch(child.attrs.get("event", "")):
                child.fail("raise needs a single event name")
        return container.children

    def build(n, parent):
        key = n.attrs.get("id", "") if parent else "#root"
        if parent and (not ID.fullmatch(key) or key in states):
            n.fail(f"missing, duplicate or invalid state id {key!r}")
        state = State(key, n, parent)
        states[key] = state
        init = None
        for c in n.children:
            if c.tag in ("state", "parallel", "final"):
                state.children.append(build(c, state))
            elif c.tag == "transition":
                if "event" not in c.attrs and "target" not in c.attrs:
                    c.fail("transition requires event or target in this profile")
                descriptors = c.attrs.get("event", "").split()
                if "event" in c.attrs and not descriptors:
                    c.fail("empty event descriptor")
                if c.attrs.get("type", "external") not in ("internal", "external"):
                    c.fail("invalid transition type")
                try:
                    events = tuple(valid_descriptor(v) for v in descriptors)
                except ValueError as e:
                    c.fail(str(e))
                t = Transition(state, c, events)
                actions(c)
                state.transitions.append(t)
                transitions.append(t)
            elif c.tag == "initial":
                if init or "initial" in n.attrs:
                    c.fail("multiple initial declarations")
                if len(c.children) != 1 or c.children[0].attrs.keys() != {"target"}:
                    c.fail("initial needs one transition with target only")
                init = c.children[0]
                state.initial_actions = actions(init)
            else:
                (state.entry if c.tag == "onentry" else state.exit).extend(actions(c))
        if n.tag in ("parallel", "scxml") and not state.children:
            n.fail("requires child states")
        if init or "initial" in n.attrs:
            origin = init or n
            initials.append((state, origin, origin.attrs.get("target" if init else "initial", "")))
        elif state.children and n.tag != "parallel":
            state.initial = state.children[0]
        return state

    root = build(node, None)

    def resolve(n, value):
        keys = value.split()
        if len(keys) != 1:
            n.fail("exactly one target id is supported")
        result = states.get(keys[0])
        if result is None or result is root:
            n.fail(f"unknown target {keys[0]!r}")
        return result

    for state, origin, value in initials:
        state.initial = resolve(origin, value)
        if not state.initial.below(state):
            origin.fail("initial must be a proper descendant")
    for t in transitions:
        if "target" in t.node.attrs:
            names = t.node.attrs["target"].split()
            if not names or len(names) != len(set(names)):
                t.node.fail("target list must contain distinct state IDs")
            t.targets = tuple(resolve(t.node, name) for name in names)
            for i, left in enumerate(t.targets):
                for right in t.targets[i + 1:]:
                    parent = next(a for a in (left, *left.ancestors())
                                  if a is right or right.below(a))
                    if parent in (left, right) or parent.kind != "parallel":
                        t.node.fail("multiple targets must be in orthogonal regions")
    return root
