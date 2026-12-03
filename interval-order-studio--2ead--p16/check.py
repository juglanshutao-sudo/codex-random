#!/usr/bin/env python3
"""Standalone certificate checker. No compiler or recognition algorithm is imported."""
import argparse
import sys

from graphio import emit, graph_from, load_json


class Rejected(ValueError):
    pass


def reachable_sets(names, edges):
    outgoing = [[] for _ in names]
    for a, b in edges:
        outgoing[a].append(b)
    closure = []
    for start in range(len(names)):
        reached = set()
        pending = list(outgoing[start])
        while pending:
            dest = pending.pop()
            if dest not in reached:
                reached.add(dest)
                pending.extend(outgoing[dest])
        closure.append(reached)
    return closure


def check(model, cert):
    names, edges = graph_from(model)
    index = {name: i for i, name in enumerate(names)}

    def known(name):
        return type(name) is str and name in index

    if type(cert) is not dict or type(cert.get("schema")) is not int or cert["schema"] != 1:
        raise Rejected("证书需要整数 schema 1")
    kind = cert.get("kind")
    if kind == "cycle":
        walk = cert.get("cycle")
        if (set(cert) != {"schema", "kind", "cycle"} or type(walk) is not list
                or len(walk) < 2 or not all(known(x) for x in walk) or walk[0] != walk[-1]
                or len(set(walk[:-1])) != len(walk) - 1):
            raise Rejected("环须为首尾相同、内部不重复的已声明事件序列")
        originals = set(edges)
        for a, b in zip(walk, walk[1:]):
            if (index[a], index[b]) not in originals:
                raise Rejected(f"环缺少原始边 {a!r} → {b!r}")
        return {"verified": True, "kind": kind, "original_edges_checked": len(walk) - 1}

    closure = reachable_sets(names, edges)
    if any(i in targets for i, targets in enumerate(closure)):
        raise Rejected("输入含有向环，此类证书需要严格偏序")
    if kind == "2+2":
        chains = cert.get("chains")
        if (set(cert) != {"schema", "kind", "chains"} or type(chains) is not list or len(chains) != 2
                or any(type(c) is not list or len(c) != 2 or not all(known(x) for x in c) for c in chains)):
            raise Rejected("障碍须给出两对已声明事件")
        nodes = [x for chain in chains for x in chain]
        if len(set(nodes)) != 4:
            raise Rejected("障碍的四个事件须互异")
        expected = {tuple(chain) for chain in chains}
        actual = {(a, b) for a in nodes for b in nodes if index[b] in closure[index[a]]}
        if actual != expected:
            raise Rejected("四点诱导的可达关系不等于所给两条独立链")
        return {"verified": True, "kind": kind, "distinct_pairs_checked": 12}
    if kind != "intervals":
        raise Rejected("未知的证书种类")
    rows = cert.get("intervals")
    if set(cert) != {"schema", "kind", "intervals"} or type(rows) is not dict or set(rows) != set(names):
        raise Rejected("区间表须恰好覆盖所有声明的事件")
    for name, pair in rows.items():
        if (type(pair) is not list or len(pair) != 2
                or any(type(x) is not int for x in pair) or pair[0] > pair[1]):
            raise Rejected(f"{name!r} 的区间须是从小到大的两个整数端点")
    for i, a in enumerate(names):
        for j, b in enumerate(names):
            encoded = rows[a][1] < rows[b][0]
            reaches = j in closure[i]
            if encoded != reaches:
                raise Rejected(f"{a!r} → {b!r}：原关系 {reaches}，端点重建 {encoded}")
    return {"verified": True, "kind": kind, "ordered_pairs_checked": len(names) ** 2}


def main():
    parser = argparse.ArgumentParser(description="独立检查给定模型和第三方证书")
    parser.add_argument("model")
    parser.add_argument("certificate")
    args = parser.parse_args()
    try:
        result = check(load_json(args.model), load_json(args.certificate))
    except Rejected as error:
        emit({"verified": False, "reason": str(error)})
        return 1
    except (ValueError, OSError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2
    emit(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
