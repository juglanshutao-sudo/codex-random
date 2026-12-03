"""Compile a closed JSON grammar to bounded, portable field instructions."""
import json
import re
from pathlib import Path

WIDTHS = {"u8": (1, "big"), "u16be": (2, "big"), "u16le": (2, "little"),
          "u32be": (4, "big"), "u32le": (4, "little")}
BYTE_LIMIT = 1048576
WORK_LIMIT = 65536


class SchemaError(ValueError):
    pass


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SchemaError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def keys(obj, required, optional, path):
    if not isinstance(obj, dict):
        raise SchemaError(f"{path}: object required")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise SchemaError(f"{path}: missing={sorted(missing)}, unknown={sorted(extra)}")


def number(value, lo, hi, path):
    if type(value) is not int or not lo <= value <= hi:
        raise SchemaError(f"{path}: expected integer in [{lo},{hi}]")
    return value


def block(fields, path, depth):
    if depth > 16 or not isinstance(fields, list):
        raise SchemaError(f"{path}: expected field list within nesting depth 16")
    seen, integers, owners, instructions = set(), {}, set(), []
    low = high = work = 0
    for i, f in enumerate(fields):
        loc = f"{path}[{i}]"
        if not isinstance(f, dict) or not isinstance(f.get("type"), str):
            raise SchemaError(f"{loc}: field type required")
        name, kind = f.get("name"), f["type"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) or name in seen:
            raise SchemaError(f"{loc}: invalid or repeated field name {name!r}")
        loc = f"{path}.{name}"
        if kind in WIDTHS:
            keys(f, ("type", "name"), ("min", "max"), loc)
            width, endian = WIDTHS[kind]
            maximum = 2 ** (8 * width) - 1
            lo = number(f.get("min", 0), 0, maximum, loc)
            hi = number(f.get("max", maximum), lo, maximum, loc)
            integers[name] = (lo, hi)
            inst = ("int", name, width, endian, lo, hi)
            a = b = width
            cost = 1
        elif kind in ("bytes", "array"):
            dim_key = "size" if kind == "bytes" else "count"
            req = ["type", "name", dim_key]
            if kind == "array":
                req.append("fields")
            dim = f.get(dim_key)
            if isinstance(dim, str):
                req.append("limit")
                if dim not in integers or dim in owners:
                    raise SchemaError(f"{loc}: {dim!r} must be an earlier local integer with one length owner")
                owners.add(dim)
                limit = number(f.get("limit"), 0, BYTE_LIMIT, loc)
                lower, representable = integers[dim]
                upper = min(limit, representable)
                if lower > upper:
                    raise SchemaError(f"{loc}: dimension cannot satisfy limit")
            else:
                limit = lower = upper = number(dim, 0, BYTE_LIMIT, loc)
            keys(f, req, (), loc)
            if kind == "bytes":
                inst = ("bytes", name, dim, limit)
                a, b, cost = lower, upper, 1
            else:
                child, ca, cb, cw = block(f["fields"], loc + "[]", depth + 1)
                inst = ("array", name, dim, limit, child)
                a, b, cost = lower * ca, upper * cb, 1 + upper * (1 + cw)
        elif kind == "switch":
            keys(f, ("type", "name", "on", "cases"), (), loc)
            tag, cases = f["on"], f["cases"]
            if not isinstance(tag, str) or tag not in integers or not isinstance(cases, dict) or not cases:
                raise SchemaError(f"{loc}: expected earlier local integer and nonempty cases")
            compiled, bounds = {}, []
            for key, children in cases.items():
                if not isinstance(key, str) or not re.fullmatch(r"0|[1-9][0-9]{0,9}", key):
                    raise SchemaError(f"{loc}: expected canonical unsigned decimal tag")
                key_int = number(int(key), *integers[tag], loc)
                child, ca, cb, cw = block(children, loc + "<" + key + ">", depth + 1)
                compiled[key_int] = child
                bounds.append((ca, cb, cw))
            inst = ("switch", name, tag, compiled)
            a, b, cost = min(v[0] for v in bounds), max(v[1] for v in bounds), 1 + max(v[2] for v in bounds)
        else:
            raise SchemaError(f"{loc}: unknown type {kind!r}")
        low += a
        high += b
        work += cost
        if high > BYTE_LIMIT or work > WORK_LIMIT:
            raise SchemaError(f"{loc}: exceeds static byte or expanded-work cap")
        seen.add(name)
        instructions.append(inst)
    return tuple(instructions), low, high, work


def compile_schema(schema):
    keys(schema, ("name", "fields"), (), "$")
    if not isinstance(schema["name"], str) or not schema["name"].strip():
        raise SchemaError("schema name must be nonempty text")
    instructions, lo, hi, work = block(schema["fields"], "$", 0)
    if not lo:
        raise SchemaError("a stream record must consume at least one byte")
    return instructions, {"min_bytes": lo, "max_bytes": hi, "max_work": work}


def generate(schema, output):
    ir, bounds = compile_schema(schema)
    runtime = Path(__file__).with_name("wire_runtime.py").read_text(encoding="utf-8")
    body = f"\nIR = {ir!r}\nBOUNDS = {bounds!r}\n" + '''
def decoder():
    return Decoder(IR)

def encode(value):
    return encode_record(IR, value)
'''
    Path(output).write_text(runtime + body, encoding="utf-8")
    return bounds
