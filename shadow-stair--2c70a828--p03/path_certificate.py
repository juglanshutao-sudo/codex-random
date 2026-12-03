"""Generate a compact certificate for K_n minus the spanning path 1..n."""


def path_certificate(n):
    if not 4 <= n <= 128:
        raise ValueError("certificate generation supports 4 ≤ n ≤ 128")
    vertices = range(1, n + 1)
    missing = [(i, i + 1) for i in range(1, n)]
    # Isolate internal vertex 2. All missing edges outside 2 must be added.
    removed = [(2, i) for i in range(4, n + 1)]
    added = [edge for edge in missing if 2 not in edge]
    return {
        "construction": "complete-minus-spanning-path-v1", "n": n,
        "missing_edges": missing, "edge_count": (n - 1) * (n - 2) // 2,
        "shadow_size": n, "minimum_shadow": n - 1, "excess": 1,
        "distance_if_vertex_omitted": [n - 2 if v in (1, n) else n - 3 for v in vertices],
        "nearest_distance": n - 3, "omitted_vertex": 2,
        "replacements": [{"remove": gone, "add": new} for gone, new in zip(removed, added)],
    }
