"""A two-call thread that changes parameter position; run before building the CLI."""
def compose(first, second):
    result = set()
    for start, middle, a in first:
        for via, end, b in second:
            if middle == via:
                result.add((start, end, a or b))
    return result


# left(x,y) -> right(y,x-1) -> left(x-1,y).
left = {(0, 1, True), (1, 0, False)}
right = {(0, 1, False), (1, 0, False)}
for graph in [left, right]:
    assert not any(start == end and strict for start, end, strict in graph)
for graph in [compose(left, right), compose(right, left)]:
    print("two-call square", sorted(graph))
    assert compose(graph, graph) == graph
    assert sum(start == end and strict for start, end, strict in graph) == 1
print("Each immediate positional baseline fails; both two-call idempotents descend.")
