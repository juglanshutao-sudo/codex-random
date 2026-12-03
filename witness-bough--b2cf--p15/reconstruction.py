"""Exact state assignments, counts and edge marginals on one unrooted tree."""
from functools import cache
from itertools import islice
from math import inf


def reconstruct(tree, names, site, tree_id, limit=3):
    """Count all minimum assignments. Emit at most limit examples, without sampling."""
    if limit < 1:
        raise ValueError("方案展示数至少为 1")
    # If every witness is missing there is a single equality pattern. The
    # concrete state has no name; none of the input cells narrows it down.
    alphabet = site.alphabet or (None,)
    states = range(len(alphabet))
    adjacent = {}
    for a, b in tree.edges:
        adjacent.setdefault(a, []).append(b)
        adjacent.setdefault(b, []).append(a)

    def node_id(vertex):
        return f"W{vertex + 1}" if vertex >= 0 else f"I{-vertex}"

    @cache
    def side(vertex, excluded):
        """(Cost, multiplicity) for each fixed vertex state on one side of a cut."""
        rows = [(0, 1) if vertex < 0 or site.masks[vertex] & (1 << i) else (inf, 0) for i in states]
        for child in adjacent[vertex]:
            if child == excluded:
                continue
            child_rows = side(child, vertex)
            child_min = min(c for c, _ in child_rows)
            min_ways = sum(w for c, w in child_rows if c == child_min)
            updated = []
            for (cost, ways), (same, same_ways) in zip(rows, child_rows):
                # A switch ties or wins only if this same state is above child_min.
                # In that case every child minimum is a different state.
                best = min(same, child_min + 1)
                choices = (same_ways if same == best else 0) + (min_ways if child_min + 1 == best else 0)
                updated.append((cost + best, ways * choices))
            rows = updated
        return rows

    anchor = -1
    root_rows = side(anchor, None)
    score = min(c for c, _ in root_rows)
    count = sum(w for c, w in root_rows if c == score)
    edges = []
    for a, b in tree.edges:
        # Pin both ends; independently minimize the remaining two components.
        left, right = side(a, b), side(b, a)
        same = sum(wa * wb for (ca, wa), (cb, wb) in zip(left, right) if ca + cb == score)
        edges.append({"nodes": [node_id(a), node_id(b)], "changed_classes": count - same})

    order = []

    def visit(vertex, parent):
        order.append((vertex, parent))
        for child in sorted(adjacent[vertex], key=node_id):
            if child != parent:
                visit(child, vertex)

    visit(anchor, None)
    assigned = {}

    def examples(index):
        if index == len(order):
            values = {node_id(v): alphabet[i] for v, i in assigned.items()}
            changes = [e["nodes"] for e in edges if values[e["nodes"][0]] != values[e["nodes"][1]]]
            yield {"states": values, "changes": changes}
            return
        vertex, parent = order[index]
        costs = [c + (parent is not None and state != assigned[parent])
                 for state, (c, _) in enumerate(side(vertex, parent))]
        best = min(costs)
        for state, val in enumerate(costs):
            if val == best:
                assigned[vertex] = state
                yield from examples(index + 1)
        assigned.pop(vertex, None)

    nodes = []
    for vertex in sorted(adjacent, key=node_id):
        rows = side(vertex, None)
        record = {"id": node_id(vertex), "possible_states": [alphabet[i] for i, (c, _) in enumerate(rows) if c == score]}
        if vertex >= 0:
            record.update(witness=names[vertex], observation=site.cells[vertex])
        nodes.append(record)
    return {
        "tree": tree_id, "newick": tree.newick, "site": site.name, "score": score,
        "alphabet": list(site.alphabet), "all_missing": not site.alphabet,
        "assignment_count": count if site.alphabet else None, "pattern_count": count,
        "nodes": nodes, "edges": edges, "examples": list(islice(examples(0), limit)),
    }


def describe_reconstruction(result):
    def render(value):
        return "〈同一未知读法〉" if value is None else value

    lines = [f"抄本枝谱　{result['tree']} / {result['site']}", result["newick"],
             f"此位点最少变化 {result['score']} 步。"]
    if result["all_missing"]:
        lines.append("全部见证缺文。各点同取某一未知读法即可达到零步；只确定一种相等模式，具体读法无法计数。")
    else:
        lines.append(f"共有 {result['assignment_count']} 项最简赋值，以下展示 {len(result['examples'])} 项。")
    lines.extend(["", "节点与读法（W 为见证，I 为假设的内部节点）"])
    for node in result["nodes"]:
        evidence = f"　{node['witness']} 所见「{node['observation']}」" if "witness" in node else ""
        possible = " / ".join(render(v) for v in node["possible_states"])
        lines.append(f"{node['id']}{evidence}　最简方案可取 {possible}")
    lines.extend(["", "变化位置（两端无方向，次数按全部最简模式计）"])
    for edge in result["edges"]:
        a, b = edge["nodes"]
        c = edge["changed_classes"]
        total = result["pattern_count"]
        status = "始终变化" if c == total else "有时变化" if c else "始终相同"
        lines.append(f"{a} — {b}　{status}　{c}/{total}")
    for i, model in enumerate(result["examples"], 1):
        values = "　".join(f"{node}={render(val)}" for node, val in model["states"].items())
        changes = "、".join(" — ".join(edge) for edge in model["changes"]) or "无"
        lines.extend(["", f"方案 {i}　{values}", f"变化边　{changes}"])
    lines.extend(["", "内部读法来自等成本模型的赋值。谱系方向、抄写年代和祖本原文仍需另外的历史证据。"])
    return "\n".join(lines) + "\n"
