"""Compute the best attainable whole-order width after forcing a prefix."""
from elimination import remove_vertex, solve_residual, trace


def copy_adjacency(adjacency):
    return {v: set(neighbors) for v, neighbors in adjacency.items()}


def choices(adjacency, peak, cache):
    rows = []
    for vertex in sorted(adjacency):
        other = copy_adjacency(adjacency)
        neighbors, fill = remove_vertex(other, vertex)
        suffix_width, suffix, _ = solve_residual(other, cache)
        rows.append({"vertex": vertex, "fill_count": len(fill), "degree": len(neighbors),
                     "remaining_width": suffix_width,
                     "attainable_width": max(peak, len(neighbors), suffix_width),
                     "optimal_completion": [vertex, *suffix]})
    return rows


def explain(graph, order=None):
    work = graph.neighbors()
    cache = {}
    optimum, _, _ = solve_residual(work, cache)
    mode = "min-fill" if order is None else "given"
    if order is None:
        order = trace(graph)["order"]
    if len(set(order)) != len(order) or not set(order) <= set(work):
        raise ValueError(f"prefix must contain distinct vertices from 1..{graph.n}")
    peak = -1
    attainable = optimum
    rows = []
    loss = None
    for index, vertex in enumerate(order):
        before = copy_adjacency(work) if loss is None else None
        previous_peak = peak
        neighbors, fill = remove_vertex(work, vertex)
        peak = max(peak, len(neighbors))
        remaining, _, _ = solve_residual(work, cache)
        attainable = max(peak, remaining)
        row = {"step": index + 1, "vertex": vertex, "fill_count": len(fill),
               "degree": len(neighbors), "peak_width": peak, "remaining_width": remaining,
               "attainable_width": attainable}
        rows.append(row)
        if loss is None and attainable > optimum:
            loss = {"step": index + 1, "prefix_before": order[:index], "chosen": vertex,
                    "choices": choices(before, previous_peak, cache)}
    return {"method": mode, "order": order, "exact_width": optimum, "steps": rows,
            "attainable_width": attainable, "gap": attainable - optimum,
            "first_loss": loss, "next_choices": choices(work, peak, cache)}


def print_choices(rows):
    print("候选点   新填边数   本步宽度   残余树宽   可达整序宽度   一条最佳续序（从候选点起）")
    for row in rows:
        print(f"{row['vertex']:5}   {row['fill_count']:7}   {row['degree']:7}   "
              f"{row['remaining_width']:7}   {row['attainable_width']:11}   "
              + " ".join(map(str, row["optimal_completion"])))


def display(report):
    print(f"原图精确树宽 {report['exact_width']}   次序来源 {report['method']}")
    print("步   消去   新填边数   本步宽度   已有峰值   残余树宽   可达整序宽度")
    for row in report["steps"]:
        print(f"{row['step']:2}   {row['vertex']:3}   {row['fill_count']:7}   {row['degree']:7}   "
              f"{row['peak_width']:7}   {row['remaining_width']:7}   {row['attainable_width']:11}")
    loss = report["first_loss"]
    if loss:
        print(f"\n第 {loss['step']} 步消去顶点 {loss['chosen']}，首次失去达到原图最优的机会。")
        print_choices(loss["choices"])
    else:
        print("\n当前前缀仍可延伸为原图最优顺序。")
    if report["next_choices"]:
        print("\n保持当前前缀，下一步可选")
        print_choices(report["next_choices"])
