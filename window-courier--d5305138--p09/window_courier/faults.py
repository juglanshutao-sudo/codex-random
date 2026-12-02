"""Observable-wire fault rules and strict per-transmission replay."""
from copy import deepcopy
import random
from .config import CourierError
from .wire import decode


class ReplayError(CourierError):
    pass


def _integer(value, label, lower, upper):
    if type(value) is not int or not lower <= value <= upper:
        raise CourierError(f"{label} must be an integer in [{lower}, {upper}]")


def validate_copies(copies):
    if not isinstance(copies, list) or len(copies) > 16:
        raise CourierError("copies must be an array of at most 16 delivery plans; [] means loss")
    for copy in copies:
        if not isinstance(copy, dict) or set(copy) - {"delay", "flip_byte"} or "delay" not in copy:
            raise CourierError("each copy requires delay and optional flip_byte")
        _integer(copy["delay"], "copy delay", 1, 10**9)
        if "flip_byte" in copy:
            _integer(copy["flip_byte"], "flip_byte", -65551, 65550)


def validate_script(script):
    if script is None:
        return []
    if not isinstance(script, dict) or set(script) != {"schema", "rules"} or script["schema"] != "window-courier-faults-v1":
        raise CourierError("fault file requires schema='window-courier-faults-v1' and rules")
    if not isinstance(script["rules"], list) or len(script["rules"]) > 10000:
        raise CourierError("rules must be an array of at most 10000 rules")
    rules = deepcopy(script["rules"])
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) - {"match", "copies", "label"} or not {"match", "copies"} <= set(rule):
            raise CourierError("fault rule requires match, copies and optional label")
        match = rule["match"]
        if not isinstance(match, dict) or set(match) - {"kind", "epoch", "seq", "nth", "tx"}:
            raise CourierError("rule match keys: kind, epoch, seq, nth, tx")
        if "kind" in match and match["kind"] not in {"DATA", "FIN", "ACK"}:
            raise CourierError("rule kind must be DATA, FIN or ACK")
        for key, hi in (("epoch", 2**32 - 1), ("seq", 65535), ("nth", 10**9), ("tx", 10**9)):
            if key in match:
                _integer(match[key], f"rule {key}", 1 if key in {"nth", "tx"} else 0, hi)
        if "label" in rule and (not isinstance(rule["label"], str) or len(rule["label"]) > 120):
            raise CourierError("rule label must be text of at most 120 characters")
        validate_copies(rule["copies"])
    return rules


class ChannelPlan:
    def __init__(self, config, script=None, replay=None, selector=None):
        self.cfg = config
        if selector is not None and (script is not None or replay is not None):
            raise CourierError("a guarded selector cannot be combined with script or replay")
        self.selector = selector
        self.rules = validate_script(script)
        if replay is not None and not isinstance(replay, list):
            raise ReplayError("replay decisions must be an array")
        self.replay = replay
        self.rng = random.Random(config.seed)
        self.occurrences = {}
        self.decisions = []

    def plan(self, raw, tick):
        packet = decode(raw, self.cfg)
        key = (packet.kind, packet.epoch, packet.seq)
        nth = self.occurrences.get(key, 0) + 1
        self.occurrences[key] = nth
        tx = len(self.decisions) + 1
        facts = {"tx": tx, "at": tick, "wire_hex": raw.hex(), "kind": packet.kind,
                 "epoch": packet.epoch, "seq": packet.seq, "nth": nth}
        if self.replay is not None:
            if tx > len(self.replay):
                raise ReplayError(f"replay exhausted before transmission {tx}")
            entry = self.replay[tx - 1]
            if not isinstance(entry, dict) or set(entry) != set(facts) | {"copies", "rule"}:
                raise ReplayError(f"invalid replay decision shape at transmission {tx}")
            for name, actual in facts.items():
                if type(entry[name]) is not type(actual) or entry[name] != actual:
                    raise ReplayError(f"replay diverged at tx={tx} field={name}")
            try:
                validate_copies(entry["copies"])
            except CourierError as exc:
                raise ReplayError(f"invalid replay copy at tx={tx}: {exc}") from exc
            entry = deepcopy(entry)
        elif self.selector is not None:
            copies, label = self.selector(raw, facts)
            validate_copies(copies)
            entry = dict(facts, copies=deepcopy(copies), rule=label)
        else:
            matching = next(((i, rule) for i, rule in enumerate(self.rules)
                             if all(facts[name] == value for name, value in rule["match"].items())), None)
            if matching is not None:
                number, rule = matching
                copies = deepcopy(rule["copies"])
                label = rule.get("label", f"rule-{number + 1}")
            else:
                loss = self.cfg.ack_loss if packet.kind == "ACK" else self.cfg.data_loss
                copies = []
                if self.rng.random() >= loss:
                    count = 2 if self.rng.random() < self.cfg.duplicate else 1
                    for _ in range(count):
                        copy = {"delay": self.rng.randint(self.cfg.delay_min, self.cfg.delay_max)}
                        if self.rng.random() < self.cfg.corrupt:
                            copy["flip_byte"] = -1
                        copies.append(copy)
                label = None
            entry = dict(facts, copies=copies, rule=label)
        for copy in entry["copies"]:
            if "flip_byte" in copy and not -len(raw) <= copy["flip_byte"] < len(raw):
                raise CourierError(f"flip_byte out of wire bounds at tx={tx}: wire length={len(raw)}")
        self.decisions.append(entry)
        return packet, entry

    def assert_consumed(self):
        if self.replay is not None and len(self.replay) != len(self.decisions):
            raise ReplayError(f"replay contains {len(self.replay) - len(self.decisions)} unused decisions")
