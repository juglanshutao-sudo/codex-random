"""One active SCXML branch: parse the supported profile and trace each microstep."""
from dataclasses import dataclass, field
import re
import xml.etree.ElementTree as ET


NS = "{http://www.w3.org/2005/07/scxml}"
ROOT = "#scxml"
ID = re.compile(r"[A-Za-z_][A-Za-z_0-9.-]*")
TOKEN = re.compile(r"[A-Za-z_0-9-]+(?:\.[A-Za-z_0-9-]+)*")


class ModelError(ValueError):
    pass


def attrs(node, allowed, where):
    extra = set(node.attrib) - set(allowed.split())
    if extra:
        raise ModelError(f"{where}: unsupported attribute {sorted(extra)[0]}")
    if (node.text or "").strip() or any((child.tail or "").strip() for child in node):
        raise ModelError(f"{where}: unexpected text")


def tag(node):
    if not node.tag.startswith(NS):
        raise ModelError(f"expected SCXML namespace on {node.tag}")
    return node.tag[len(NS):]


def labels(node, where):
    result = []
    for child in node:
        if tag(child) != "log":
            raise ModelError(f"{where}: unsupported action {tag(child)} (use log label)")
        attrs(child, "label", where + "/log")
        if len(child) or not child.get("label", "").strip():
            raise ModelError(f"{where}/log: expected a label and no children")
        result.append(child.get("label"))
    return result


@dataclass
class Transition:
    events: list
    target: str
    kind: str
    logs: list


@dataclass
class State:
    parent: str
    initial: str = None
    children: list = field(default_factory=list)
    histories: list = field(default_factory=list)
    transitions: list = field(default_factory=list)
    entry: list = field(default_factory=list)
    exit: list = field(default_factory=list)


@dataclass
class History:
    parent: str
    kind: str
    default: str
    logs: list


def transition(node, where):
    attrs(node, "event target type", where)
    kind = node.get("type", "external")
    if kind not in ("external", "internal"):
        raise ModelError(f"{where}: invalid type {kind!r}")
    events = node.get("event", "").split()
    if not events:
        raise ModelError(f"{where}: eventless transition outside history is unsupported")
    for event in events:
        if event != "*" and not TOKEN.fullmatch(event.removesuffix(".*")):
            raise ModelError(f"{where}: invalid event descriptor {event!r}")
    return Transition(events, node.get("target"), kind, labels(node, where))


class Chart:
    def __init__(self, data):
        try:
            xml = ET.fromstring(data)
        except ET.ParseError as exc:
            raise ModelError(f"XML: {exc}") from exc
        if tag(xml) != "scxml":
            raise ModelError("expected scxml root")
        attrs(xml, "version initial name datamodel", "scxml")
        if xml.get("version") != "1.0" or xml.get("datamodel", "null") != "null":
            raise ModelError("expected version 1.0 and omitted or null datamodel")
        self.states = {ROOT: State(None, xml.get("initial"))}
        self.histories = {}
        for node in xml:
            if tag(node) != "state":
                raise ModelError(f"scxml: unsupported child {tag(node)}")
            self.read_state(node, ROOT, 1)
        if not self.states[ROOT].children:
            raise ModelError("scxml: at least one state required")
        self.validate()

    def new_id(self, node):
        name = node.get("id", "")
        if not ID.fullmatch(name):
            raise ModelError(f"{tag(node)}: expected explicit ASCII id, got {name!r}")
        if name in self.states or name in self.histories:
            raise ModelError(f"duplicate id {name!r}")
        return name

    def read_state(self, node, parent, depth):
        if depth > 128:
            raise ModelError("maximum supported state depth is 128")
        name = self.new_id(node)
        attrs(node, "id initial", name)
        state = self.states[name] = State(parent, node.get("initial"))
        self.states[parent].children.append(name)
        for child in node:
            kind = tag(child)
            where = f"{name}/{kind}"
            if kind == "state":
                self.read_state(child, name, depth + 1)
            elif kind == "history":
                self.read_history(child, name)
            elif kind == "transition":
                state.transitions.append(transition(child, where))
            elif kind in ("onentry", "onexit"):
                attrs(child, "", where)
                dest = state.entry if kind == "onentry" else state.exit
                dest.extend(labels(child, where))
            else:
                raise ModelError(f"{where}: unsupported element")

    def read_history(self, node, owner):
        name = self.new_id(node)
        attrs(node, "id type", name)
        kind = node.get("type", "shallow")
        if kind not in ("shallow", "deep"):
            raise ModelError(f"{name}: unknown history type {kind!r}")
        if len(node) != 1 or tag(node[0]) != "transition":
            raise ModelError(f"{name}: expected one default transition")
        default = node[0]
        attrs(default, "target", f"{name}/transition")
        self.histories[name] = History(owner, kind, default.get("target"), labels(default, name))
        self.states[owner].histories.append(name)

    def path(self, state):
        result = []
        while state is not None:
            result.append(state)
            state = self.states[state].parent
        return result[::-1]

    def validate(self):
        for name, state in self.states.items():
            if state.initial is None and state.children:
                state.initial = state.children[0]
            if state.initial is not None and state.initial not in state.children:
                raise ModelError(f"{name}: initial {state.initial!r} must name a direct child state")
            for tr in state.transitions:
                if tr.target is None:
                    continue
                if tr.target not in self.states and tr.target not in self.histories or tr.target == ROOT:
                    raise ModelError(f"{name}: unknown or unsupported single target {tr.target!r}")
                if tr.target in self.histories and self.histories[tr.target].parent in self.path(name):
                    raise ModelError(f"{name}: history {tr.target} must be targeted from outside its owner in this profile")
        for name, hist in self.histories.items():
            if hist.default not in self.states or hist.parent not in self.path(hist.default)[:-1]:
                raise ModelError(f"{name}: default {hist.default!r} must name a descendant state of {hist.parent}")
            if hist.kind == "shallow" and self.states[hist.default].parent != hist.parent:
                raise ModelError(f"{name}: shallow default {hist.default!r} must be a direct child of {hist.parent}")


def matches(descriptor, event):
    if descriptor == "*":
        return True
    prefix = descriptor.removesuffix(".*")
    return event == prefix or event.startswith(prefix + ".")


class Machine:
    def __init__(self, chart):
        self.chart = chart
        self.path = [ROOT]
        self.memory = {}

    def enter(self, target, history=None):
        steps = []
        target_path = self.chart.path(target)
        while self.chart.states[target_path[-1]].children:
            target_path.append(self.chart.states[target_path[-1]].initial)
        for name in target_path[len(self.path):]:
            self.path.append(name)
            steps.append(["enter", name])
            steps.extend(["entry.log", name, msg] for msg in self.chart.states[name].entry)
            if history and self.chart.histories[history].parent == name:
                steps.extend(["default.log", history, msg] for msg in self.chart.histories[history].logs)
        return steps

    def row(self, event, before, chosen, domain, steps):
        return dict(event=event, before=before, transition=chosen, domain=domain,
                    steps=steps, active=self.path[1:], memory=self.memory.copy())

    def start(self):
        steps = self.enter(self.chart.states[ROOT].initial)
        return self.row(None, [], None, None, steps)

    def select(self, event):
        for name in reversed(self.path[1:]):
            for tr in self.chart.states[name].transitions:
                if any(matches(d, event) for d in tr.events):
                    return name, tr
        return None, None

    def step(self, event):
        if not isinstance(event, str) or not TOKEN.fullmatch(event):
            raise ModelError(f"invalid external event {event!r}")
        before = self.path[1:]
        source, tr = self.select(event)
        if tr is None:
            return self.row(event, before, None, None, [["ignored", event]])
        chosen = dict(source=source, target=tr.target, type=tr.kind, descriptors=tr.events)
        action = [["transition.log", source, label] for label in tr.logs]
        if tr.target is None:
            return self.row(event, before, chosen, None, action)

        # The exit domain is evaluated against history as it stood before exit.
        history = self.chart.histories.get(tr.target)
        domain_target = self.memory.get(tr.target, history.default) if history else tr.target
        ancestors = self.chart.path(domain_target)[:-1]
        if tr.kind == "internal" and source in ancestors:
            domain = source
        else:
            domain = next(n for n in reversed(self.chart.path(source)[:-1]) if n in ancestors)
        boundary = self.path.index(domain) + 1
        exiting = self.path[boundary:][::-1]
        steps = []
        for name in exiting:
            for hid in self.chart.states[name].histories:
                hist = self.chart.histories[hid]
                saved = self.path[-1] if hist.kind == "deep" else self.path[self.path.index(name) + 1]
                self.memory[hid] = saved
                steps.append(["remember", hid, saved])
        for name in exiting:
            steps.append(["exit", name])
            steps.extend(["exit.log", name, msg] for msg in self.chart.states[name].exit)
        del self.path[boundary:]
        steps.extend(action)
        # An ancestor transition can exit the history owner in this very microstep.
        # SCXML resolves the entry target after those snapshots have been taken.
        target = tr.target
        default_history = None
        if history:
            if tr.target in self.memory:
                target = self.memory[tr.target]
                steps.append(["restore", tr.target, target])
            else:
                target = history.default
                default_history = tr.target
                steps.append(["default", tr.target, target])
        steps.extend(self.enter(target, default_history))
        return self.row(event, before, chosen, domain, steps)
