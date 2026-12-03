"""Observe the regrouping and ordering risk using only Python's native syntax."""
import json
import platform


def leaf(cls, key):
    exc = cls("same")
    exc.key = key
    return exc


def show(exc):
    if isinstance(exc, ExceptionGroup):
        return {"group": exc.message, "children": [show(e) for e in exc.exceptions]}
    return {"id": exc.key, "type": type(exc).__name__, "message": exc.args[0]}


def probe():
    a, b, c = leaf(ValueError, "a"), leaf(KeyError, "b"), leaf(ValueError, "c")
    d, e = leaf(TypeError, "d"), leaf(OSError, "e")
    root = ExceptionGroup("batch", [a, ExceptionGroup("peer", [b, ExceptionGroup("inner", [c, d])]), e])
    logs = []
    replacement = leaf(RuntimeError, "fresh")
    try:
        try:
            raise root
        except* ValueError as caught:
            logs.append(["value", show(caught)])
            raise
        except* LookupError as caught:
            logs.append(["lookup", show(caught)])
            raise replacement
        except* RuntimeError as caught:
            logs.append(["runtime", show(caught)])
        except* TypeError as caught:
            logs.append(["type", show(caught)])
    except Exception as end:
        final = show(end)
    return {"python": platform.python_version(), "implementation": platform.python_implementation(),
            "input": show(root), "executed": logs, "output": final}


if __name__ == "__main__":
    result = probe()
    new, original = result["output"]["children"]
    assert new["id"] == "fresh"
    assert [x[0] for x in result["executed"]] == ["value", "lookup", "type"]
    assert original["children"][1]["children"][0]["children"][0]["id"] == "c"
    assert original["children"][-1]["id"] == "e"
    print(json.dumps(result, ensure_ascii=False, indent=2))
