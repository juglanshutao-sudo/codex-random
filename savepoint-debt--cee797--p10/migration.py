"""Validate the small migration input language before evaluating any step."""
import re
from dataclasses import dataclass
from typing import Any


class InputError(ValueError):
    pass


@dataclass(frozen=True)
class Schema:
    pt: str = "parent"
    pk: str = "id"
    ct: str = "child"
    ck: str = "id"
    fk: str = "p"
    timing: str = "deferred"
    on_delete: str = "NO ACTION"
    on_update: str = "NO ACTION"


def fields(obj, required, optional, path):
    if not isinstance(obj, dict):
        raise InputError(f"{path}: expected an object")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    if missing or unknown:
        raise InputError(f"{path}: missing {sorted(missing)}, unknown {sorted(unknown)}")


def identifier(value, path):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise InputError(f"{path}: expected an ASCII identifier")
    return value


def choice(obj, name, options, default):
    value = obj.get(name, default)
    if value not in options:
        raise InputError(f"schema.{name}: expected one of {options}")
    return value


def table(obj, default, child=False):
    names = ("table", "key", "reference") if child else ("table", "key")
    if obj is None:
        return (default, "id", "p") if child else (default, "id")
    fields(obj, names, (), f"schema.{default}")
    values = tuple(identifier(obj[x], f"schema.{default}.{x}") for x in names)
    if values[0].lower().startswith("sqlite_"):
        raise InputError(f"schema.{default}.table: SQLite reserves sqlite_*")
    return values


INTEGER_LIMIT = 2 ** 63
SIGNATURES = {
    "begin": (), "commit": (), "rollback": (),
    "savepoint": ("name",), "rollback_to": ("name",), "release": ("name",),
    "insert_parent": ("id",), "delete_parent": ("id",), "update_parent": ("id", "new_id"),
    "insert_child": ("id", "parent"), "delete_child": ("id",), "update_child": ("id", "parent"),
}


def parse(document: Any):
    fields(document, ("operations",), ("schema",), "$")
    obj = document.get("schema", {})
    fields(obj, (), ("parent", "child", "timing", "on_delete", "on_update"), "schema")
    for key in ("parent", "child"):
        if key in obj and obj[key] is None:
            raise InputError(f"schema.{key}: expected an object")
    pt, pk = table(obj.get("parent"), "parent")
    ct, ck, fk = table(obj.get("child"), "child", True)
    if pt.lower() == ct.lower() or ck.lower() == fk.lower():
        raise InputError("schema: table names and the two child column names must be distinct")
    schema = Schema(pt, pk, ct, ck, fk, choice(obj, "timing", ("immediate", "deferred"), "deferred"),
                    choice(obj, "on_delete", ("NO ACTION", "RESTRICT"), "NO ACTION"),
                    choice(obj, "on_update", ("NO ACTION", "RESTRICT"), "NO ACTION"))
    ops = document["operations"]
    if not isinstance(ops, list):
        raise InputError("operations: expected an array")
    for i, op in enumerate(ops):
        path = f"operations[{i}]"
        name = op.get("op") if isinstance(op, dict) else None
        if not isinstance(name, str) or name not in SIGNATURES:
            raise InputError(f"{path}.op: unknown operation")
        args = SIGNATURES[name]
        fields(op, ("op", *args), (), path)
        for arg in args:
            val = op[arg]
            if arg == "name":
                identifier(val, f"{path}.{arg}")
            elif arg == "parent" and val is None:
                continue
            elif type(val) is not int or not -INTEGER_LIMIT <= val < INTEGER_LIMIT:
                raise InputError(f"{path}.{arg}: expected a signed 64-bit integer")
    return schema, ops
