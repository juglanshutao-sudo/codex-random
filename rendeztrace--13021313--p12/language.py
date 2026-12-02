"""Parsing and canonical identity for the finite rendezvous language."""
import hashlib
import json
import re
from dataclasses import dataclass

IDENT = r"[A-Za-z_][A-Za-z_0-9]*"


@dataclass(frozen=True)
class Program:
    names: tuple
    code: tuple

    def digest(self):
        serial = json.dumps(list(zip(self.names, self.code)), separators=(",", ":"))
        return hashlib.sha256(serial.encode()).hexdigest()


def parse(text):
    processes = {}
    for number, line in enumerate(text.splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        name, sep, actions = line.partition(":")
        name = name.strip()
        if not sep or not re.fullmatch(IDENT, name):
            raise ValueError(f"line {number}: expected a process name followed by ':'")
        if name in processes:
            raise ValueError(f"line {number}: duplicate process {name}")
        ops = tuple(actions.split())
        for index, op in enumerate(ops, 1):
            if not re.fullmatch(r"[!?]" + IDENT, op):
                raise ValueError(f"line {number}, action {index}: invalid action {op!r}")
        processes[name] = ops
    if not processes:
        raise ValueError("expected at least one process declaration")
    return Program(tuple(processes), tuple(processes.values()))


def terminal_certificate(digest, outcome, events, pc):
    return {"format": "rendeztrace-witness-1", "program": digest, "outcome": outcome,
            "events": events, "pc": list(pc)}
