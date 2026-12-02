"""Explain an individual full beta step using paths in its source and result."""
from calculus import App, Bound, Lam, free_names, locate, parse, render, shift


def address(path):
    return None if path is None else ".".join(("root", *path))


def changes(body, prefix="", depth=0):
    """Indices affected by removing the redex binder, in source-tree order."""
    if isinstance(body, Bound) and body.index >= depth:
        yield prefix, depth, body.index
    elif isinstance(body, Lam):
        yield from changes(body.body, prefix + "B", depth + 1)
    elif isinstance(body, App):
        yield from changes(body.fn, prefix + "L", depth)
        yield from changes(body.arg, prefix + "R", depth)


def explain(row):
    if row["action"] != "reduce":
        if row["selected"] is None:
            yield "no redex in this frame"
        else:
            yield f"pending redex at {row['selected']}; no substitution performed"
        return

    term = parse(row["term"])
    path = "".join(row["selected"].split(".")[1:])
    redex, _ = locate(term, path)
    arg_path = path + "R"
    argument = redex.arg
    free = sorted(free_names(argument))
    free_display = "{" + ", ".join(free) + "}" if free else "∅"
    yield "function  " + render(term, at=path + "L")
    yield f"argument  {render(term, at=arg_path)}   index {render(argument, indices=True)}   global free = {free_display}"

    replacements = 0
    lifted = {}
    for relative, depth, index in changes(redex.fn.body):
        before = address(path + "LB" + relative)
        after = address(path + relative)
        if depth == index:
            replacements += 1
            if depth not in lifted:
                lifted[depth] = render(shift(argument, depth), indices=True)
            unit = "binder" if depth == 1 else "binders"
            yield (f"replace   {before} #{index} → {after} {lifted[depth]}"
                   f"   |   crossed {depth} {unit}")
        else:
            yield f"reindex   {before} #{index} → {after} #{index - 1}   |   one binder removed"
    if replacements == 0:
        yield "discard   binder has no occurrences; argument is unused"
