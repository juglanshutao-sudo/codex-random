"""Trace a JSON description of an ExceptionGroup through ordered except* handlers."""
import argparse
import builtins
import json
import sys

# Single-string constructor and a stable class name are part of the trace format.
_TYPE_NAMES = (
    "Exception ArithmeticError FloatingPointError OverflowError ZeroDivisionError "
    "AssertionError AttributeError EOFError ImportError ModuleNotFoundError "
    "LookupError IndexError KeyError NameError UnboundLocalError OSError "
    "BlockingIOError ChildProcessError ConnectionError BrokenPipeError "
    "ConnectionAbortedError ConnectionRefusedError ConnectionResetError FileExistsError "
    "FileNotFoundError InterruptedError IsADirectoryError NotADirectoryError PermissionError "
    "ProcessLookupError TimeoutError RuntimeError NotImplementedError RecursionError "
    "StopIteration TypeError ValueError UnicodeError"
).split()
LEAF_TYPES = {name: getattr(builtins, name) for name in _TYPE_NAMES}
MATCH_TYPES = {**LEAF_TYPES, "BaseException": BaseException}


class InputError(ValueError):
    pass


def fields(item, expected, path):
    if not isinstance(item, dict):
        raise InputError(f"{path}: expected an object")
    missing = expected - item.keys()
    extra = item.keys() - expected
    if missing or extra:
        raise InputError(f"{path}: missing {sorted(missing)}, unexpected {sorted(extra)}")


def name(value, path, used):
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{path}: expected a nonempty ID")
    if value in used:
        raise InputError(f"{path}: duplicate ID {value!r}")
    used.add(value)


def text_value(value, path):
    if not isinstance(value, str):
        raise InputError(f"{path}: expected a string")


def known_type(value, allowed, path):
    if not isinstance(value, str) or value not in allowed:
        raise InputError(f"{path}: unsupported exception type {value!r} (see --types)")


def check_leaf(node, path, ids):
    fields(node, {"id", "type", "message"}, path)
    name(node["id"], f"{path}.id", ids)
    known_type(node["type"], LEAF_TYPES, f"{path}.type")
    text_value(node["message"], f"{path}.message")


def index_tree(node, path, position, ids, originals):
    if isinstance(node, dict) and "group" in node:
        fields(node, {"group", "children"}, path)
        text_value(node["group"], f"{path}.group")
        children = node["children"]
        if not isinstance(children, list) or not children:
            raise InputError(f"{path}.children: expected a nonempty array")
        for i, child in enumerate(children):
            index_tree(child, f"{path}.children[{i}]", [*position, i], ids, originals)
    else:
        check_leaf(node, path, ids)
        originals[node["id"]] = (node, position)


def validate(document):
    fields(document, {"tree", "handlers"}, "$")
    root = document["tree"]
    if not isinstance(root, dict) or "group" not in root:
        raise InputError("$.tree: the root must be an ExceptionGroup")
    ids, originals = set(), {}
    index_tree(root, "$.tree", [], ids, originals)
    if not isinstance(document["handlers"], list):
        raise InputError("$.handlers: expected an array")
    handlers = set()
    for i, rule in enumerate(document["handlers"]):
        path = f"$.handlers[{i}]"
        action = rule.get("action") if isinstance(rule, dict) else None
        expected = {"id", "types", "action"}
        if action == "raise_new":
            expected.add("exception")
        fields(rule, expected, path)
        name(rule["id"], f"{path}.id", handlers)
        if action not in ("swallow", "reraise", "raise_matched", "raise_new"):
            raise InputError(f"{path}.action: expected swallow, reraise, raise_matched or raise_new")
        if not isinstance(rule["types"], list) or not rule["types"]:
            raise InputError(f"{path}.types: expected a nonempty array of types")
        for j, value in enumerate(rule["types"]):
            known_type(value, MATCH_TYPES, f"{path}.types[{j}]")
        if action == "raise_new":
            check_leaf(rule["exception"], f"{path}.exception", ids)
    return originals


def project(node, selected):
    """Prune by stable leaf ID. Preserve original sibling order and all live ancestors."""
    if "id" in node:
        return dict(node) if node["id"] in selected else None
    children = [part for child in node["children"] if (part := project(child, selected)) is not None]
    return {"group": node["group"], "children": children} if children else None


def analyze(document, *, explain=False):
    if sys.version_info < (3, 11, 4):
        raise InputError("analysis requires Python 3.11.4+ for native single-replacement semantics")
    originals = validate(document)
    root = document["tree"]
    remaining, reraised = set(originals), set()
    sources = {key: {"id": key, "origin": "original", "path": path, "handler": None,
                     "outcome": "unmatched"} for key, (_, path) in originals.items()}
    parts, steps, routing = [], [], []
    for rule in document["handlers"]:
        classes = tuple(MATCH_TYPES[t] for t in rule["types"])
        matched = {key for key in remaining if issubclass(LEAF_TYPES[originals[key][0]["type"]], classes)}
        remaining.difference_update(matched)
        action = rule["action"]
        matched_tree = project(root, matched)
        steps.append({"handler": rule["id"], "action": action, "executed": bool(matched),
                      "matched": matched_tree, "remaining": project(root, remaining)})
        for key in matched:
            sources[key].update(handler=rule["id"], outcome={"swallow": "swallowed",
                                "reraise": "reraised", "raise_matched": "explicitly_raised",
                                "raise_new": "replaced"}[action])
        if action == "reraise":
            reraised.update(matched)
        if matched and action == "raise_matched":
            parts.append(matched_tree)
        if matched and action == "raise_new":
            exc = dict(rule["exception"])
            parts.append(exc)
            sources[exc["id"]] = {"id": exc["id"], "origin": "handler", "handler": rule["id"],
                                  "outcome": "raised_new", "path": None}

        if explain and matched and action in ("raise_new", "raise_matched"):
            routing.append({"kind": action, "handler": rule["id"],
                            "source_ids": [key for key in originals if key in matched],
                            "context": matched_tree if action == "raise_new" else None})

    retained = remaining | reraised
    old = project(root, retained)
    if old is not None:
        parts.append(old)
        if explain:
            routing.append({"kind": "original_projection", "handler": None,
                            "source_ids": [key for key in originals if key in retained],
                            "context": None})
    final = None
    if parts:
        final = parts[0] if len(parts) == 1 else {"group": "", "children": parts}
    result = {"steps": steps, "status": "propagated" if parts else "handled",
              "final": final, "leaves": list(sources.values())}
    if explain:
        for i, entry in enumerate(routing):
            entry["final_path"] = [i] if len(parts) > 1 else []
        result["propagation"] = routing
    return result


def unique_members(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON member {key!r}")
        result[key] = value
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Analysis targets Python 3.11.4+ except* semantics.")
    parser.add_argument("input", nargs="?", default="-", help="UTF-8 JSON file, or - for stdin")
    parser.add_argument("--types", action="store_true", help="list supported types and exit")
    parser.add_argument("--explain", action="store_true",
                        help="include final branch paths, source leaf IDs and implicit contexts")
    args = parser.parse_args(argv)
    try:
        if args.types:
            result = {"leaves": sorted(LEAF_TYPES), "matches": sorted(MATCH_TYPES)}
        else:
            if args.input == "-":
                doc = json.load(sys.stdin, object_pairs_hook=unique_members)
            else:
                with open(args.input, encoding="utf-8") as source:
                    doc = json.load(source, object_pairs_hook=unique_members)
            result = analyze(doc, explain=args.explain)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"bough: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
