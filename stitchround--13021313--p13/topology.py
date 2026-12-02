"""Work one operation against an ordered run of available stitch tops."""

CONSUMED = {"sc": 1, "inc": 1, "dec": 2}
MADE = {"sc": 1, "inc": 2, "dec": 1}


def make_stitch(round_no, position, op, parents, source):
    return {"id": f"{round_no}.{position}", "op": op, "parents": parents,
            "children": [], "next": None, "source": source}


def work(round_no, previous, cursor, current, op, source):
    take = CONSUMED[op]
    parents = previous[cursor:cursor + take]
    if len(parents) < take:
        raise ValueError(f"{op} needs {take} previous stitch tops, {len(parents)} available before marker")
    parent_ids = [p["id"] for p in parents]
    for _ in range(MADE[op]):
        stitch = make_stitch(round_no, len(current) + 1, op, parent_ids, source)
        current.append(stitch)
        for p in parents:
            p["children"].append(stitch["id"])
    return cursor + take


def close(stitches):
    for i, stitch in enumerate(stitches):
        stitch["next"] = stitches[(i + 1) % len(stitches)]["id"]
