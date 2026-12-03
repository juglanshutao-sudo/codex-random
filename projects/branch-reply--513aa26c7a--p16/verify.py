"""Certificate checker. Uses graph edges directly and refines one combined partition."""
from lts import Invalid


def require(condition, message):
    if not condition:
        raise Invalid(message)


def index(value, size, name):
    require(type(value) is int and 0 <= value < size, f"{name} 的索引无效")
    return value


def fields(obj, names, name):
    require(isinstance(obj, dict) and set(obj) == set(names), f"{name} 的字段无效")


def state_pair(value, left, right):
    require(isinstance(value, list) and len(value) == 2, "pair 须含两个状态索引")
    return (index(value[0], len(left.states), "左状态"),
            index(value[1], len(right.states), "右状态"))


def partitions(left, right):
    """Yield depth-0 then each strict refinement (including no duplicate fixed point)."""
    n = len(left.states)
    outgoing = [[(e.label, e.target) for e in row] for row in left.out]
    outgoing.extend([(e.label, n + e.target) for e in row] for row in right.out)
    colors = [0] * len(outgoing)
    yield colors
    old_size = 1
    while True:
        palette = {}
        next_colors = []
        for src, row in enumerate(outgoing):
            signature = colors[src], frozenset((a, colors[dest]) for a, dest in row)
            next_colors.append(palette.setdefault(signature, len(palette)))
        if len(palette) == old_size:
            return
        yield next_colors
        old_size = len(palette)
        colors = next_colors


def verify_relation(left, right, cert):
    rows = cert["relation"]
    require(isinstance(rows, list), "relation 须为数组")
    relation = {state_pair(row, left, right) for row in rows}
    require(len(rows) == len(relation), "relation 含重复项")
    require((left.initial, right.initial) in relation, "relation 缺少初态对")
    for x, y in relation:
        for e in left.out[x]:
            require(any(e.label == f.label and (e.target, f.target) in relation
                        for f in right.out[y]), "左方迁移缺少关系内应答")
        for f in right.out[y]:
            require(any(e.label == f.label and (e.target, f.target) in relation
                        for e in left.out[x]), "右方迁移缺少关系内应答")
    last = None
    for colors in partitions(left, right):
        last = colors
    offset = len(left.states)
    expected = {(x, y) for x in range(offset) for y in range(len(right.states))
                if last[x] == last[offset + y]}
    require(relation == expected, "relation 未列出整个最大不动点")


def verify_strategy(left, right, cert):
    nodes = cert["nodes"]
    require(isinstance(nodes, list) and nodes, "nodes 须为非空数组")
    pairs = []
    for node in nodes:
        fields(node, ("pair", "round", "side", "edge", "responses"), "策略结点")
        pairs.append(state_pair(node["pair"], left, right))
        require(type(node["round"]) is int and node["round"] >= 1, "轮次须为正整数")
        require(node["side"] in ("left", "right"), "攻击侧无效")
        require(isinstance(node["responses"], list), "responses 须为数组")
    require(len(pairs) == len(set(pairs)), "策略中有重复的状态对")
    require(pairs[0] == (left.initial, right.initial), "策略根须为初态对")
    reached = set()
    pending = [0]
    while pending:
        i = pending.pop()
        if i in reached:
            continue
        reached.add(i)
        node = nodes[i]
        x, y = pairs[i]
        from_left = node["side"] == "left"
        attackers = left.out[x] if from_left else right.out[y]
        defenders = right.out[y] if from_left else left.out[x]
        require(type(node["edge"]) is int, "攻击边索引无效")
        attack = next((e for e in attackers if e.row == node["edge"]), None)
        require(attack is not None, "指定攻击边不从当前状态出发")
        expected = {e.row: e for e in defenders if e.label == attack.label}
        for reply in node["responses"]:
            fields(reply, ("edge", "node"), "防守应答")
            row = reply["edge"]
            require(type(row) is int and row in expected, "重复或非法的防守边")
            defense = expected.pop(row)
            child = index(reply["node"], len(nodes), "应答结点")
            ends = (attack.target, defense.target) if from_left else (defense.target, attack.target)
            require(pairs[child] == ends, "应答结点与两边终点不符")
            require(nodes[child]["round"] < node["round"], "应答轮次未严格下降")
            pending.append(child)
        require(not expected, "缺少合法的同标号防守边")
    require(len(reached) == len(nodes), "策略含未从根引用的结点")
    # Split depth in the disjoint union equals the first failed approximation.
    # Check the reported number itself, not merely that it decreases down every path.
    offset = len(left.states)
    unresolved = set(range(len(nodes)))
    for depth, colors in enumerate(partitions(left, right)):
        for i in tuple(unresolved):
            x, y = pairs[i]
            if colors[x] != colors[offset + y]:
                require(nodes[i]["round"] == depth, "报告的剔除轮次有误")
                unresolved.remove(i)
        if not unresolved:
            return
    raise Invalid("策略中含实际等价的状态对")


def verify(left, right, cert):
    require(isinstance(cert, dict) and type(cert.get("equivalent")) is bool,
            "证书缺少布尔结论")
    positive = cert["equivalent"]
    fields(cert, ("format", "inputs", "equivalent", "relation" if positive else "nodes"), "证书")
    require(cert["format"] == "branch-reply/1", "未知证书格式")
    require(cert["inputs"] == [left.sha256, right.sha256], "输入文件 SHA-256 与证书不符")
    if positive:
        verify_relation(left, right, cert)
    else:
        verify_strategy(left, right, cert)
