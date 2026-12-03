"""Independent replay and proof checker. Does not call the placement algorithm."""
from data import fingerprint, instance, positions, require


def shape(obj, *fields):
    require(type(obj) is dict and set(obj) == set(fields), f"预期字段 {fields}")


def distance(start, occupied, edges):
    # Given the start, each resident has at most one different destination.
    seen = set()
    while start in occupied:
        if start in seen:
            return None
        seen.add(start)
        a, b = edges[occupied[start]]
        start = b if a == start else a
    return len(seen)


def check_component(witness, failed_key, prefix):
    shape(witness, "slots", "keys", "deficit")
    slots, keys = witness["slots"], witness["keys"]
    require(type(slots) is list and all(type(s) is int for s in slots)
            and len(slots) == len(set(slots)), "见证中的槽地址无效或重复")
    require(type(keys) is list and all(type(k) is str for k in keys)
            and len(keys) == len(set(keys)), "见证中的键无效或重复")
    slots, keys = set(slots), set(keys)
    require(failed_key in keys and keys <= prefix.keys(), "见证必须包含失败键且限于本次前缀")
    # Check exact component without rebuilding the producer's adjacency lists.
    parent = {s: s for s in slots}

    def root(s):
        while parent[s] != s:
            parent[s] = parent[parent[s]]
            s = parent[s]
        return s

    for k, (a, b) in prefix.items():
        if k in keys:
            require(a in slots and b in slots, "见证漏掉候选端点")
            parent[root(a)] = root(b)
        else:
            require(a not in slots and b not in slots, "见证漏掉同分量的键")
    require(len({root(s) for s in slots}) == 1, "见证分量不连通")
    require(type(witness["deficit"]) is int and
            witness["deficit"] == len(keys) - len(slots) > 0, "局部需求须大于容量")


def verify(obj, report, mode="optimal"):
    require(mode in ("optimal", "canonical"), "校验模式无效")
    slots, edges = instance(obj)
    names = list(edges)
    shape(report, "format", "input_sha256", "steps", "failure", "table", "unattempted")
    require(report["format"] == "eviction-atlas/1" and report["input_sha256"] == fingerprint(obj),
            "报告版本或输入指纹不匹配")
    steps = report["steps"]
    require(type(steps) is list and len(steps) <= len(names), "步骤数无效")
    table = {}
    for i, step in enumerate(steps):
        shape(step, "key", "moves", "to")
        key = names[i]
        require(step["key"] == key, f"第 {i+1} 步键顺序不符")
        lengths = [distance(s, table, edges) for s in edges[key]]
        viable = [(d, idx) for idx, d in enumerate(lengths) if d is not None]
        moves = step["moves"]
        require(type(moves) is list and viable and len(moves) == min(viable)[0],
                f"{key!r} 搬迁数与最短可行长度不符")
        if mode == "canonical":
            preferred = edges[key][min(viable)[1]]
            require(step["to"] == preferred, f"{key!r} 等长候选顺序不符，预期入槽 {preferred}")
        for move in moves:
            shape(move, "key", "from", "to")
            resident, src, dst = move["key"], move["from"], move["to"]
            require(type(src) is int and type(dst) is int and src in table and
                    table[src] == resident and dst not in table and dst in edges[resident],
                    f"{key!r} 的搬迁不合法")
            table[dst] = table.pop(src)
        dest = step["to"]
        require(type(dest) is int and dest in edges[key] and dest not in table,
                f"{key!r} 最终落点不合法")
        table[dest] = key
    i = len(steps)
    failed = report["failure"]
    if i == len(names):
        require(failed is None, "全部键成功时 failure 应为 null")
        remaining = []
    else:
        shape(failed, "key", "component")
        require(failed["key"] == names[i], "失败键与前缀不符")
        prefix = {k: edges[k] for k in names[:i+1]}
        check_component(failed["component"], names[i], prefix)
        remaining = names[i+1:]
    require(report["unattempted"] == remaining, "未尝试键不符")
    require(type(report["table"]) is list, "表必须是列表")
    for row in report["table"]:
        shape(row, "slot", "key")
        require(type(row["slot"]) is int, "槽号须为整数")
    require(report["table"] == positions(table), "终表与重放结果不符")
    return {"verified": True, "mode": mode, "inserted": i, "slots": slots,
            "relocations": sum(len(step["moves"]) for step in steps),
            "failure": failed["key"] if failed else None}
