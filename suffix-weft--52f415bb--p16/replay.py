"""Human-readable replay derived only from a verified codebook and certificate."""
import json
from collections import defaultdict

from checker import proof_edges


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def line(number, action, left, right, left_over, right_over):
    return (f"{number}. {action}  左余 {quote(left_over)}，右余 {quote(right_over)}"
            f"  左长 {left}，右长 {right}，累计 {max(left, right)}")


def expanded(names, table):
    return " | ".join(quote(table[n]) for n in names) if names else "∅"


def collision(table, proof):
    parses = proof["parses"]
    stream = proof["stream"]
    for label, names in zip(("左", "右"), parses):
        yield f"{label}解析 {quote(names)}  {expanded(names, table)}"
    positions = [0, 0]
    lengths = [0, 0]
    turn = 0
    while any(pos < len(names) for pos, names in zip(positions, parses)):
        turn += 1
        if turn == 1:
            advance = [side for side in (0, 1) if parses[side]]
        else:
            available = [side for side in (0, 1) if positions[side] < len(parses[side])]
            advance = [min(available, key=lambda i: lengths[i])]
        actions = []
        for side in advance:
            name = parses[side][positions[side]]
            positions[side] += 1
            word = table[name]
            start = lengths[side]
            if not stream.startswith(word, start):
                raise ValueError("回放码字与公共流冲突")
            lengths[side] += len(word)
            actions.append(f"{'左右'[side]}追加 {quote(name)}={quote(word)}")
        left, right = lengths
        shared = min(left, right)
        yield line(turn, "，".join(actions), left, right, stream[shared:left], stream[shared:right])
    if lengths != [len(stream), len(stream)] or parses[0] == parses[1]:
        raise ValueError("终点互核失败")
    yield (f"终点互核：左右均拼成 {quote(stream)}，余串为空。"
           f"累计 {len(stream)} 码点与已核准的最短长度下界相等。")


def cycle_path(starts, adjacency):
    """Iterative DFS from each real seed. Return an entry path and one back-edge."""
    finished = set()
    for seed in starts:
        first = seed[1]
        if first in finished:
            continue
        path = [seed]
        active = {first: 0}
        stack = [iter(adjacency[first])]
        while stack:
            edge = next(stack[-1], None)
            if edge is None:
                finished.add(path[-1][1])
                del active[path[-1][1]]
                path.pop()
                stack.pop()
                continue
            target = edge[1]
            if target in active:
                return path + [edge], active[target]
            if target not in finished:
                active[target] = len(path)
                path.append(edge)
                stack.append(iter(adjacency[target]))
    return [], None


def cycle_walk(table, path, entry):
    seed_names = path[0][2]
    texts = [table[n] for n in seed_names]
    parses = [[n] for n in seed_names]
    for index, (_, target, names, _) in enumerate(path):
        if index:
            side = 0 if len(texts[0]) < len(texts[1]) else 1
            name = names[0]
            parses[side].append(name)
            texts[side] += table[name]
            action = f"{'左右'[side]}追加 {quote(name)}={quote(table[name])}"
        else:
            action = "，".join(f"{label}追加 {quote(n)}={quote(table[n])}"
                              for label, n in zip(("左", "右"), seed_names))
        shared = min(map(len, texts))
        left_over = texts[0][shared:]
        right_over = texts[1][shared:]
        if texts[0][:shared] != texts[1][:shared] or (left_over or right_over) != target:
            raise ValueError("循环回放与闭包边不相符")
        marker = "  ← 入环" if index == entry else ""
        yield line(index+1, action, len(texts[0]), len(texts[1]), left_over, right_over) + marker
    if path[-1][1] != path[entry][1] or not path[-1][1]:
        raise ValueError("循环终点互核失败")
    for label, message in zip(("左", "右"), parses):
        yield f"{label}解析 {quote(message)}  {expanded(message, table)}"
    yield (f"循环终点互核：余串 {quote(path[-1][1])} 与第 {entry+1} 步的入环余串相同。"
           "短边可沿同一组码字再次追赶。")


def closure(table, proof):
    states = proof["closed_residuals"]
    starts = []
    adjacency = defaultdict(list)
    for edge in proof_edges(table, states):
        start, end, names, cost = edge
        if start is None:
            starts.append(edge)
            source = "起点"
        else:
            adjacency[start].append(edge)
            source = quote(start)
        terms = "、".join(f"{quote(n)}={quote(table[n])}" for n in names)
        yield f"闭包边 {source} → {quote(end)}  使用 {terms}，新增长度 {cost}"
    path, entry = cycle_path(starts, adjacency)
    if path:
        yield "从初始分歧走到一个可达循环："
        yield from cycle_walk(table, path, entry)
    else:
        yield "从初始分歧可达的余串图无循环。"
    count = sum(len(edges) for edges in adjacency.values())
    yield (f"闭包终点互核：{len(starts)} 条初始边、{count} 条后继边均进入"
           f"已核准的 {len(states)} 个非空余串之内，两种分段无法对齐。")


def replay(table, proof):
    if proof["verdict"] == "ambiguous":
        yield from collision(table, proof)
    else:
        yield from closure(table, proof)
