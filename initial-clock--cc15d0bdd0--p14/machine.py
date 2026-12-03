"""Synchronous tick machine. Each pre site owns one cell, sampled at tick end."""
import operator
from dataclasses import dataclass
from language import Diagnostic


BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul, "=": operator.eq,
          "<>": operator.ne, "<": operator.lt, "<=": operator.le, ">": operator.gt,
          ">=": operator.ge, "and": operator.and_, "or": operator.or_}


@dataclass(frozen=True)
class Undefined:
    sites: frozenset

    def to_json(self):
        return {"undefined": sorted(self.sites)}


def value(expr, env, cells, first):
    op = expr.op
    if op == "name":
        return env[expr.token.text]
    if op == "literal":
        raw = expr.token.text
        return raw == "true" if raw in ("true", "false") else int(raw)
    if op == "pre":
        return cells[expr.token.at]
    if op == "->":
        return value(expr.args[0 if first else 1], env, cells, first)
    if op == "if":
        cond = value(expr.args[0], env, cells, first)
        if isinstance(cond, Undefined):
            return cond
        return value(expr.args[1 if cond else 2], env, cells, first)
    args = [value(arg, env, cells, first) for arg in expr.args]
    missing = [arg.sites for arg in args if isinstance(arg, Undefined)]
    if missing:
        return Undefined(frozenset().union(*missing))
    if op == "neg":
        return -args[0]
    if op == "not":
        return not args[0]
    return BINARY[op](*args)


def encode(v):
    return v.to_json() if isinstance(v, Undefined) else v


class Machine:
    def __init__(self, node):
        self.node = node
        self.tick = 0
        self.cells = {r.token.at: Undefined(frozenset({r.token.at})) for r in node.registers}

    def step(self, inputs):
        t = self.tick
        if not isinstance(inputs, dict) or inputs.keys() != self.node.inputs.keys():
            raise Diagnostic(f"tick {t}: expected exactly these inputs: {list(self.node.inputs)}")
        env = dict(inputs)
        for name, kind in self.node.inputs.items():
            expected = int if kind == "int" else bool
            if type(env[name]) is not expected:
                raise Diagnostic(f"tick {t}: {name} expects {kind}, got {env[name]!r}")
        first = t == 0
        for name in self.node.order["initial" if first else "later"]:
            env[name] = value(self.node.equations[name], env, self.cells, first)
        # No cell changes until every register has read the same old bank.
        next_cells = {r.token.at: value(r.args[0], env, self.cells, first)
                      for r in self.node.registers}
        state = {"tick": t, "inputs": {name: env[name] for name in self.node.inputs},
                 "outputs": {s: encode(env[s]) for s in self.node.outputs},
                 "locals": {s: encode(env[s]) for s in self.node.locals},
                 "cells": {k: {"read": encode(v), "write": encode(next_cells[k])}
                           for k, v in self.cells.items()}}
        self.cells = next_cells
        self.tick += 1
        return state
