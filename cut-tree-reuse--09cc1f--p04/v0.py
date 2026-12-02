"""First mechanism trial: find a real tie where only the second witness works."""
from itertools import combinations
import json
import networkx as nx


def main():
    g = nx.path_graph(4)
    nx.set_edge_attributes(g, 2, "capacity")
    tree = nx.gomory_hu_tree(g)
    path = nx.shortest_path(tree, 0, 3)
    update = (0, 1)
    g[0][1]["capacity"] += 1
    checks = []
    for a, b in zip(path, path[1:]):
        cut_tree = tree.copy()
        cut_tree.remove_edge(a, b)
        side = set(nx.node_connected_component(cut_tree, a))
        checks.append({
            "tree_edge": [a, b], "side": sorted(side),
            "separates_update": len(set(update) & side) == 1,
            "new_capacity": nx.cut_size(g, side, weight="capacity"),
        })
    partitions = [{0, *c} for k in range(3) for c in combinations([1, 2], k)]
    optimum = min(nx.cut_size(g, s, weight="capacity") for s in partitions)
    assert checks[0]["separates_update"] and any(
        not c["separates_update"] and c["new_capacity"] == optimum for c in checks[1:]
    )
    print(json.dumps({"pair": [0, 3], "update": [0, 1, 3], "old": 2,
                      "exhaustive_new": optimum, "partitions": len(partitions),
                      "witnesses": checks}, indent=2))


if __name__ == "__main__":
    main()
