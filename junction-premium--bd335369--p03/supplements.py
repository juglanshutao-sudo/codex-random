"""Post-review comparisons; keep the preregistered scan independently replayable."""
import csv
from fractions import Fraction

from experiment import dump
from steiner import Graph, family, solve
from verification import oracle


RULES = ("first", "few", "many")


def table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def save_witness(path, graph, result):
    dump(path, {**graph.data(), "tie_rule": result["tie_rule"], "solution": result})


def sensitivity(out):
    """Paired results for the same graphs under all three supported tie policies."""
    out.mkdir(parents=True, exist_ok=True)
    observations, groups = [], {}
    for delta in (1, 2):
        counts = dict.fromkeys(RULES, 0)
        crossed = []
        for seed in range(32):
            g = family(5, 4, 7, delta, seed)
            flags = {}
            for rule in RULES:
                result = solve(g, rule)
                flags[rule] = result["at_least_20_percent"]
                counts[rule] += int(flags[rule])
                observations.append({"delta": delta, "seed": seed, "tie_rule": rule,
                                     "kmb": result["kmb"]["cost"], "optimum": result["optimum"]["cost"],
                                     "ratio": result["ratio"], "at_least_20": flags[rule]})
                if delta == 1 and seed == 15 and rule in ("first", "many"):
                    save_witness(out/f"seed15-{rule}.json", g, result)
            if len(set(flags.values())) > 1:
                crossed.append(seed)
        groups[str(delta)] = {"seeds": 32, "at_least_20": counts, "changed_classification": crossed}
    table(out/"paired.csv", observations)
    dump(out/"sensitivity.json", groups)
    return groups


def distinct_family(k, h):
    """Direct edges have different prices 2h-j; all lie strictly between h and 2h."""
    g = family(k, h, 2*h)
    edges = []
    j = 0
    for (a, b), price in sorted(g.weights.items()):
        if a in g.terminals and b in g.terminals:
            j += 1
            price -= j
        edges.append([a, b, price])
    return Graph.read({"terminals": list(g.terminals), "edges": edges})


def bound_study(out):
    """Compare exact equality, unique shortest paths, and a unique closure MST."""
    out.mkdir(parents=True, exist_ok=True)
    settings = [(mode, k, h) for mode in ("tie", "strict") for k in range(3,8)
                for h in (4, 10, 100, 1000)]
    settings.extend(("distinct", 7, h) for h in (100, 1000, 10000))
    rows = []
    for mode, k, h in settings:
        g = distinct_family(k, h) if mode == "distinct" else family(k, h, 2*h - int(mode == "strict"))
        direct = [(a,b,w) for (a,b),w in g.weights.items() if a in g.terminals and b in g.terminals]
        low, high = min(w for _,_,w in direct), max(w for _,_,w in direct)
        # Even the cheapest no-hub tree costs more than a star, and all direct
        # edges exceed a spoke. This certifies the unique optimum and leaf count.
        if low <= h or (k-1)*low <= k*h:
            raise AssertionError("the leaf-count argument does not apply")
        bound = Fraction(2*(k-1),k)
        optimum = oracle(g)
        direct_mst = oracle(Graph.read({"terminals": list(g.terminals), "edges": direct}))
        for rule in RULES:
            result = solve(g, rule)
            expected_cost = k*h if mode == "tie" and rule == "many" else direct_mst
            if result["optimum"]["cost"] != optimum or optimum != k*h or result["kmb"]["cost"] != expected_cost:
                raise AssertionError("measured certificate disagrees with the star or direct-tree minimum")
            ratio = Fraction(result["ratio"])
            gap = bound - ratio
            if gap < 0:
                raise AssertionError("ratio exceeds KMB bound")
            rows.append(dict(mode=mode, k=k, spoke=h, min_direct=low, max_direct=high,
                             tie_rule=rule, unique_terminal_shortest_paths=high < 2*h,
                             unique_closure_mst=mode == "distinct", optimum_leaves=k,
                             kmb=expected_cost, optimum=optimum, ratio=str(ratio),
                             bound=str(bound), gap=str(gap)))
            if k == 7 and ((h == 100 and mode in ("strict", "tie") and rule == "first") or
                            (h == 10000 and mode == "distinct" and rule == "first")):
                save_witness(out/f"{mode}.json", g, result)
    table(out/"bounds.csv", rows)
    chosen = [r for r in rows if r["k"] == 7 and r["tie_rule"] == "first" and
              ((r["spoke"] == 100 and r["mode"] != "distinct") or r["mode"] == "distinct")]
    result = {"graphs": len(settings), "solves": len(rows), "examples": chosen}
    dump(out/"bounds.json", result)
    return result
