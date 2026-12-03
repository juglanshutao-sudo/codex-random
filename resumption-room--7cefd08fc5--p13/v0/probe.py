"""A higher-order reference for the forwarding law, independent of the frame VM."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    name: str
    payload: int
    next: object


def bind(tree, f):
    if isinstance(tree, Request):
        return Request(tree.name, tree.payload, lambda x: bind(tree.next(x), f))
    return f(tree)


def handle(tree, ret, clauses):
    if not isinstance(tree, Request):
        return ret(tree)
    def resume(value):
        return handle(tree.next(value), ret, clauses)
    if tree.name in clauses:
        return clauses[tree.name](tree.payload, resume)
    return Request(tree.name, tree.payload, resume)


def probe():
    results = []
    def twice(payload, resume):
        for x in (payload, payload + 1):
            results.append(resume(x))
        return sum(results)

    body = bind(Request("pick", 2, lambda x: x), lambda x: 10 + x)
    inner = handle(body, lambda x: 100 + x, {})
    outer = handle(inner, lambda x: 1000 + x, {"pick": twice})
    assert (results, outer) == ([1112, 1113], 2225)
    print(f"forwarded pick(2); branch values {results}; clause result {outer}")


if __name__ == "__main__":
    probe()
