"""Independent checker for the minimality proof and its two bytecode witnesses."""
from dataclasses import dataclass

from language import Problem, parse
from machine import inspect_code


@dataclass
class Witness:
    heights: list[int]
    end_pc: list[int]
    first: list[str]


def decode_witness(code, nodes, mode):
    """Match the postfix instruction stream to individual source occurrences."""
    heights = inspect_code(code)
    if len(code) != len(nodes):
        raise Problem(f"{mode}: instruction count differs from source")
    pending = [len(nodes) - 1]
    end_pc = [0] * len(nodes)
    first = ["-"] * len(nodes)
    # A postfix subtree ends at its operator. Reading backwards exposes the
    # second-evaluated child before the first; an R opcode identifies which.
    for pc in reversed(range(len(code))):
        i = pending.pop()
        node = nodes[i]
        ins = code[pc]
        reverse = ins[0].startswith("R")
        op = ins[0][1:] if reverse else ins[0]
        if op != node.op or not node.children and ins[1] != node.value:
            raise Problem(f"{mode} pc {pc}: subtree differs from source node {i}")
        if reverse and mode == "left":
            raise Problem(f"left pc {pc}: reverse operator in fixed order")
        end_pc[i] = pc
        if len(node.children) == 2:
            first[i] = "right" if reverse else "left"
        pending.extend(reversed(node.children) if reverse else node.children)
    return Witness(heights, end_pc, first)


def check_package(package):
    keys = {"format", "source", "proof", "left", "optimal"}
    if type(package) is not dict or set(package) != keys or package["format"] != "stack-contours/1":
        raise Problem("invalid stack-contours/1 package fields or version")
    nodes = parse(package["source"])
    proof = package["proof"]
    if type(proof) is not list or len(proof) != len(nodes):
        raise Problem("proof length differs from syntax tree")
    for i, node in enumerate(nodes):
        row = proof[i]
        fields = {"min", "left"}
        if len(node.children) == 2:
            fields |= {"lr", "rl"}
        if type(row) is not dict or set(row) != fields or any(type(v) is not int for v in row.values()):
            raise Problem(f"node {i}: malformed proof row")
        if not node.children:
            correct = row["min"] == row["left"] == 1
        elif len(node.children) == 1:
            child = proof[node.children[0]]
            correct = row["min"] == child["min"] and row["left"] == child["left"]
        else:
            l, r = (proof[c] for c in node.children)
            # Independent equal-rank rule for the optimal lower bound.
            minimum = l["min"] + 1 if l["min"] == r["min"] else max(l["min"], r["min"])
            correct = (row["min"] == minimum and row["lr"] == max(l["min"], 1 + r["min"])
                       and row["rl"] == max(r["min"], 1 + l["min"])
                       and row["left"] == max(l["left"], 1 + r["left"]))
        if not correct:
            raise Problem(f"node {i}: invalid lower bound or child-order costs")
    witnesses = {}
    for mode, field in (("left", "left"), ("optimal", "min")):
        witness = decode_witness(package[mode], nodes, mode)
        if max(witness.heights) != proof[-1][field]:
            raise Problem(f"{mode} peak disagrees with proof")
        witnesses[mode] = witness
    return nodes, witnesses


def verify(package):
    nodes, _ = check_package(package)
    return nodes
