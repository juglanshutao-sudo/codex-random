"""Exact single-edge sensitivity in simple, unweighted bipartite graphs."""
import argparse
from collections import deque
import json
from pathlib import Path


class Invalid(ValueError):
    pass


class Graph:
    def __init__(self, left, right, edges, baseline=None):
        for names in (left, right):
            if not isinstance(names, list) or len(names) > 64:
                raise Invalid("每侧顶点须为最多 64 个名称的数组。")
            if any(not isinstance(x, str) or not x.strip() or len(x) > 80 for x in names):
                raise Invalid("顶点名称须为 1–80 个字符的非空字符串。")
            if len(set(names)) != len(names):
                raise Invalid("同侧的顶点名称必须唯一。")
        self.left, self.right = left, right
        self.n, self.m = len(left), len(right)
        self.edges = self._pairs(edges, "edges")
        self.adj = [[] for _ in left]
        for i, j in sorted(self.edges):
            self.adj[i].append(j)
        if baseline is None:
            self.baseline = self.maximum()
        else:
            self.baseline = self._pairs(baseline, "baseline")
            if (not self.baseline <= self.edges or
                    any(len({e[s] for e in self.baseline}) != len(self.baseline) for s in (0, 1))):
                raise Invalid("基准必须是图中端点互不重复的资格集合。")
            if self.search(self.baseline)[0]:
                raise Invalid("指定基准没有达到最大指派数。")

    def _pairs(self, value, name):
        if not isinstance(value, list) or len(value) > 1024:
            raise Invalid(f"{name} 须为最多 1024 项的二元数组。")
        pairs = set()
        for e in value:
            if not isinstance(e, (tuple, list)) or len(e) != 2:
                raise Invalid(f"{name} 中的资格须形如 [员工索引, 岗位索引]。")
            i, j = e
            if type(i) is not int or type(j) is not int or not (0 <= i < self.n and 0 <= j < self.m):
                raise Invalid(f"{name} 存在无效的顶点索引。")
            if (i, j) in pairs:
                raise Invalid(f"{name} 存在重复资格。")
            pairs.add((i, j))
        return pairs

    @classmethod
    def from_json(cls, d):
        if not isinstance(d, dict) or not {"left", "right", "edges"} <= d.keys():
            raise Invalid("JSON 必须含 left、right、edges，可另含 baseline。")
        return cls(d["left"], d["right"], d["edges"], d.get("baseline"))

    def search(self, matching, removed=None):
        """On failure parent holds the two alternating reachable sets."""
        mate_l = dict(matching)
        mate_r = {j: i for i, j in matching}
        parent = {i: None for i in range(self.n) if i not in mate_l}
        queue = deque(parent)
        while queue:
            i = queue.popleft()
            for j in self.adj[i]:
                v = self.n + j
                if (i, j) == removed or mate_l.get(i) == j or v in parent:
                    continue
                parent[v] = i
                if j not in mate_r:
                    path = []
                    while v is not None:
                        path.append(v)
                        v = parent[v]
                    return path[::-1], parent
                nxt = mate_r[j]
                if nxt not in parent:
                    parent[nxt] = v
                    queue.append(nxt)
        return [], parent

    def path_edges(self, path):
        return [(a, b - self.n) if k % 2 == 0 else (b, a - self.n)
                for k, (a, b) in enumerate(zip(path, path[1:]))]

    def maximum(self):
        matching = set()
        while True:
            path, _ = self.search(matching)
            if not path:
                return matching
            matching.symmetric_difference_update(self.path_edges(path))

    def delete(self, edge):
        if edge not in self.edges:
            raise Invalid("撤销的资格必须存在于图中。")
        base = self.baseline
        path, cover, cost = [], None, 0
        after = base
        if edge in base:
            after = base - {edge}
            vertices, seen = self.search(after, edge)
            path = self.path_edges(vertices)
            if path:
                after ^= set(path)
                cost = len(base - after)
            else:
                cost = None
                cover = {"left": [i for i in range(self.n) if i not in seen],
                         "right": [j for j in range(self.m) if self.n + j in seen]}
        return {"edge": edge, "size": len(after), "loss": len(base) - len(after),
                "cost": cost, "path": path, "cover": cover, "matching": sorted(after)}

    def document(self):
        return {"left": self.left, "right": self.right, "edges": sorted(self.edges),
                "baseline": sorted(self.baseline)}

    def report(self):
        return {**self.document(), "size": len(self.baseline),
                "deletions": [self.delete(e) for e in sorted(self.edges)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="逐边计算最大指派数、最短改派和顶点覆盖证书。")
    parser.add_argument("graph", type=Path, help="UTF-8 图 JSON 文件")
    parser.add_argument("--edge", type=int, nargs=2, metavar=("LEFT", "RIGHT"), help="只撤销一条指定资格")
    args = parser.parse_args()
    try:
        graph = Graph.from_json(json.loads(args.graph.read_text(encoding="utf-8")))
        result = graph.report() if args.edge is None else graph.delete(tuple(args.edge))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
