"""Pure finite sequential specifications. Plugins must implement this same contract."""
from dataclasses import dataclass
from copy import deepcopy
import importlib
from .history import HistoryError, canonical, same


@dataclass(frozen=True)
class Transition:
    state: object
    result: object


class Model:
    """Return finite transitions; never mutate state or operation inputs.

    State must be JSON-serializable. The default full canonical key is exact.
    Plugins do not partition. Importing a plugin runs trusted user Python code.
    """
    name = "custom"

    def initial(self, value):
        return deepcopy(value)

    def validate(self, op):
        pass

    def transitions(self, state, op):
        raise NotImplementedError

    def key(self, state):
        return canonical(state)


def fields(op, names):
    if set(op.args) != set(names):
        raise HistoryError(f"{op.id}: {op.name} expects args {sorted(names)}")


def named_key(key):
    if type(key) is not str or not key:
        raise HistoryError("key must be a nonempty string")


class Register(Model):
    name = "cas-register"

    def validate(self, op):
        schema = {"read": (), "write": ("value",), "cas": ("expected", "value")}
        if op.name not in schema:
            raise HistoryError(f"{op.id}: unknown {self.name} operation {op.name!r}")
        fields(op, schema[op.name])

    def transitions(self, state, op):
        if op.name == "read":
            yield Transition(state, state)
        elif op.name == "write":
            yield Transition(op.args["value"], None)
        else:
            match = same(state, op.args["expected"])
            yield Transition(op.args["value"] if match else state, match)


class KeyedRegister(Model):
    name = "keyed-register"

    def initial(self, value):
        if type(value) is not dict:
            raise HistoryError("keyed-register initial must be an object")
        for key in value:
            named_key(key)
        return deepcopy(value)

    def validate(self, op):
        schema = {"read": ("key",), "write": ("key", "value"),
                  "cas": ("key", "expected", "value"), "read_many": ("keys",),
                  "write_many": ("values",)}
        if op.name not in schema:
            raise HistoryError(f"{op.id}: unknown keyed-register operation {op.name!r}")
        fields(op, schema[op.name])
        if "key" in op.args:
            named_key(op.args["key"])
        elif op.name == "read_many":
            keys = op.args["keys"]
            if type(keys) is not list or not keys:
                raise HistoryError("read_many needs a nonempty list of distinct keys")
            for key in keys:
                named_key(key)
            if len(keys) != len(set(keys)):
                raise HistoryError("read_many keys must be distinct")
        else:
            if type(op.args["values"]) is not dict or not op.args["values"]:
                raise HistoryError("write_many needs a nonempty values object")
            for key in op.args["values"]:
                named_key(key)

    def footprint(self, op):
        if op.name == "read_many":
            return tuple(op.args["keys"])
        if op.name == "write_many":
            return tuple(op.args["values"])
        return (op.args["key"],)

    def transitions(self, state, op):
        args = op.args
        if op.name == "read_many":
            yield Transition(state, {k: state.get(k) for k in args["keys"]})
        elif op.name == "write_many":
            yield Transition({**state, **args["values"]}, None)
        else:
            key = args["key"]
            value = state.get(key)
            if op.name == "read":
                yield Transition(state, value)
            elif op.name == "write":
                yield Transition({**state, key: args["value"]}, None)
            else:
                match = same(value, args["expected"])
                yield Transition({**state, key: args["value"]} if match else state, match)


class Queue(Model):
    name = "queue"

    def initial(self, value):
        if type(value) is not list:
            raise HistoryError("queue initial must be a list")
        return deepcopy(value)

    def validate(self, op):
        if op.name not in ("enqueue", "dequeue", "peek"):
            raise HistoryError(f"{op.id}: unknown queue operation {op.name!r}")
        fields(op, ("value",) if op.name == "enqueue" else ())

    def transitions(self, state, op):
        if op.name == "enqueue":
            yield Transition(state + [op.args["value"]], None)
        else:
            result = {"empty": False, "value": state[0]} if state else {"empty": True}
            yield Transition(state[1:] if state and op.name == "dequeue" else state, result)


class SetModel(Model):
    name = "set"

    def initial(self, value):
        if type(value) is not list:
            raise HistoryError("set initial must be a list of distinct JSON values")
        keys = [canonical(v) for v in value]
        if len(set(keys)) != len(keys):
            raise HistoryError("set initial contains duplicates")
        return sorted(deepcopy(value), key=canonical)

    def validate(self, op):
        if op.name not in ("add", "remove", "contains", "snapshot"):
            raise HistoryError(f"{op.id}: unknown set operation {op.name!r}")
        fields(op, () if op.name == "snapshot" else ("value",))

    def transitions(self, state, op):
        if op.name == "snapshot":
            yield Transition(state, state)
            return
        value = op.args["value"]
        exists = any(same(value, v) for v in state)
        if op.name == "contains":
            yield Transition(state, exists)
        elif op.name == "add":
            yield Transition(state if exists else sorted(state + [value], key=canonical), not exists)
        else:
            yield Transition([v for v in state if not same(v, value)], exists)


def get_model(name):
    builtins = {c.name: c for c in (Register, KeyedRegister, Queue, SetModel)}
    if name in builtins:
        return builtins[name]()
    if name.startswith("python:") and name.count(":") == 2:
        _, module, attribute = name.split(":")
        try:
            factory = getattr(importlib.import_module(module), attribute)
            model = factory()
        except Exception as exc:
            raise HistoryError(f"cannot load model {name}: {exc}") from exc
        if not isinstance(model, Model):
            raise HistoryError("plugin factory must return history_witness.models.Model")
        return model
    raise HistoryError(f"unknown model {name!r}; choose cas-register, keyed-register, queue, set or python:module:factory")
