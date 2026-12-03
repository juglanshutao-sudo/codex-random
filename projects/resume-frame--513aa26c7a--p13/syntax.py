"""Validate the JSON grammar before execution and locate mistakes with JSON Pointers."""
import json
from machine import Fault, pointer


def read(path):
    def object_with_unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate key {key!r}")
            result[key] = value
        return result
    with open(path, encoding="utf-8") as source:
        return json.load(source, object_pairs_hook=object_with_unique_keys)


def validate(root):
    def require(ok, path, message):
        if not ok:
            raise Fault("syntax", path, message)

    def name(value, path):
        require(isinstance(value, str) and bool(value), path, "expected a nonempty name")

    def array(value, count, path):
        require(isinstance(value, list) and len(value) == count, path, f"expected {count} items")

    def visit(node, path, depth):
        require(depth <= 96, path, "AST nesting exceeds 96")
        require(isinstance(node, dict) and len(node) == 1, path, "expected a single-tag expression")
        tag, arg = next(iter(node.items()))
        p = pointer(path, tag)
        def descend(value, *indices):
            visit(value, pointer(p, *indices), depth + 1)
        if tag == "int":
            require(type(arg) is int, p, "expected an integer")
        elif tag == "var":
            name(arg, p)
        elif tag in ("perform", "resume", "let", "add"):
            array(arg, 3 if tag == "let" else 2, p)
            if tag == "add":
                descend(arg[0], 0)
            else:
                name(arg[0], pointer(p, 0))
            descend(arg[1], 1)
            if tag == "let":
                descend(arg[2], 2)
        elif tag == "handle":
            require(isinstance(arg, dict) and set(arg) == {"body", "return", "ops"}, p,
                    "expected body, return and ops")
            descend(arg["body"], "body")
            ret = pointer(p, "return")
            array(arg["return"], 2, ret)
            name(arg["return"][0], pointer(ret, 0))
            descend(arg["return"][1], "return", 1)
            ops = pointer(p, "ops")
            require(isinstance(arg["ops"], dict), ops, "expected a clause map")
            for op, clause in arg["ops"].items():
                at = pointer(ops, op)
                name(op, at)
                array(clause, 3, at)
                for i in (0, 1):
                    name(clause[i], pointer(at, i))
                descend(clause[2], "ops", op, 2)
        else:
            raise Fault("syntax", p, "unknown expression tag")
    visit(root, "", 0)
