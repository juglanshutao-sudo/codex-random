"""Deterministic, side-effect-free asset actions for Rebuild Trace."""
import hashlib
import io
import json
import re
import zipfile

LIMIT = 32 * 1024 * 1024
ENGINE = "assets/1"
ACTIONS = {"copy", "concat", "json", "zip", "checksums"}


class BuildError(ValueError):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise BuildError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def load_json(data):
    def invalid(value):
        raise BuildError(f"invalid JSON number {value}")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def local_name(name):
    if (not isinstance(name, str) or not name or len(name) > 240 or
            any(not re.fullmatch(r"[\w.-]+", part) or part in {".", ".."}
                for part in name.split("/"))):
        raise BuildError(f"expected a relative slash-separated name, got {name!r}")
    return name


def disjoint(names):
    names = list(names)
    entries = set(names)
    if len(entries) != len(names):
        raise BuildError("duplicate destination name")
    for name in names:
        parts = name.split("/")
        if any("/".join(parts[:i]) in entries for i in range(1, len(parts))):
            raise BuildError(f"file and directory collide at {name}")


def validate(rule):
    if not isinstance(rule, dict) or set(rule) != {"action", "inputs"}:
        raise BuildError("each rule needs action and inputs")
    action, inputs = rule["action"], rule["inputs"]
    if not isinstance(inputs, list) or not inputs or not all(isinstance(i, str) for i in inputs):
        raise BuildError("inputs must be a nonempty list of references")
    if not isinstance(action, dict) or not isinstance(action.get("op"), str) or action["op"] not in ACTIONS:
        raise BuildError("unknown asset action")
    op = action["op"]
    if op in {"copy", "json"} and len(inputs) != 1:
        raise BuildError(f"{op} requires exactly one input")
    fields = {"op"}
    if op == "concat":
        fields.add("separator")
        if not isinstance(action.get("separator", ""), str):
            raise BuildError("concat separator must be a string")
    if op in {"checksums", "zip"}:
        fields.add("names")
        names = action.get("names")
        if not isinstance(names, list) or len(names) != len(inputs):
            raise BuildError(f"{op} requires one member name for each input")
        disjoint([local_name(n) for n in names])
    if set(action) - fields:
        raise BuildError(f"unexpected {op} option")


def apply(action, blocks):
    op = action["op"]
    if op == "copy":
        result = blocks[0]
    elif op == "json":
        result = encode(load_json(blocks[0]))
    elif op == "concat":
        sep = action.get("separator", "").encode("utf-8")
        if sum(map(len, blocks)) + len(sep) * (len(blocks) - 1) > LIMIT:
            raise BuildError("concatenated asset exceeds 32 MiB")
        result = sep.join(blocks)
    else:
        entries = sorted(zip(action["names"], blocks))
        if op == "checksums":
            result = "".join(f"{digest(data)}  {name}\n" for name, data in entries).encode()
        else:
            if sum(map(len, blocks)) > LIMIT:
                raise BuildError("ZIP payload exceeds 32 MiB")
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as archive:
                for name, data in entries:
                    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, data)
            result = buffer.getvalue()
    if len(result) > LIMIT:
        raise BuildError("asset exceeds 32 MiB")
    return result
