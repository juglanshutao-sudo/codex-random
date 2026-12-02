"""Throwaway three-cell probe, before adding a parser, index, CLI or cache."""
import json


def try_branch(flag):
    stack, edges = [], []
    code = {
        "A1": lambda read: flag,
        "B1": lambda read: read("C1") if read("A1") else 8,
        "C1": lambda read: read("B1"),
    }

    def visit(name):
        if stack:
            edges.append([stack[-1], name])
        if name in stack:
            raise ValueError(" -> ".join(stack[stack.index(name):] + [name]))
        stack.append(name)
        try:
            return code[name](visit)
        finally:
            stack.pop()

    try:
        value = visit("B1")
    except ValueError as error:
        value = str(error)
    return {"switch": flag, "value": value, "read_edges": edges}


if __name__ == "__main__":
    outputs = [try_branch(flag) for flag in (0, 1, 0)]
    assert [row["value"] for row in outputs] == [8, "B1 -> C1 -> B1", 8]
    assert outputs[0]["read_edges"] == outputs[2]["read_edges"] == [["B1", "A1"]]
    print(json.dumps(outputs, indent=2))
