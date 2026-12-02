"""Enumerate every spanning tree on a small open grid and compare route objectives."""
import argparse
import csv
import json
import math
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from grid import bfs, build, route


def census(width, height):
    spec = dict(name="census", width=width, height=height, root=[0,0], blocked=[], pairs=[])
    # Bound the combination count before building any graph from user input.
    if min(width,height)<1 or width*height>20 or width*height<2:
        raise ValueError("choose a grid with 2 to 20 vertices")
    graph, root, edges, _ = build(spec)
    if math.comb(len(edges), len(graph)-1) > 120000:
        raise ValueError("exhaustive census supports up to 120000 candidate edge sets")
    root_paths = bfs(graph, root)
    reference = {v:len(route(root_paths, root,v))-1 for v in graph}
    rows=[]
    for index_set in combinations(range(len(edges)), len(graph)-1):
        tree={v:[] for v in graph}
        for i in index_set:
            a,b=edges[i];tree[a].append(b);tree[b].append(a)
        parent=bfs(tree,root)
        if len(parent)!=len(graph):
            continue
        trips=sorted(len(route(parent,a,b))-1 for a,b in edges)
        rows.append(dict(mask=sum(1<<i for i in index_set), edge_mean=str(Fraction(sum(trips),len(edges))),
                         edge_p95=trips[math.ceil(.95*len(edges))-1],edge_max=trips[-1],
                         preserves_root_distances=all(len(route(parent,root,v))-1==reference[v] for v in graph)))
    summary=dict(width=width,height=height,edge_order=edges,trees=len(rows),
                 root_distance_preserving=sum(r["preserves_root_distances"] for r in rows),
                 uniform_p95_counts=dict(sorted(Counter(r["edge_p95"] for r in rows).items())))
    # Exhibit a strict reversal between mean stretch and 95th-percentile stretch, when one exists.
    by_tail={}
    for r in rows:
        values=by_tail.setdefault(r["edge_p95"],[])
        values.append((Fraction(r["edge_mean"]),r["mask"]))
    summary["strict_metric_reversal"]=None
    for high in sorted(by_tail):
        low_mean,low_mean_mask=min(by_tail[high])
        for low in sorted(t for t in by_tail if t<high):
            high_mean,high_mean_mask=max(by_tail[low])
            if low_mean<high_mean:
                summary["strict_metric_reversal"]={"smaller_mean_larger_p95":low_mean_mask,
                                                   "larger_mean_smaller_p95":high_mean_mask}
                return rows,summary
    return rows,summary


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("width",type=int);cli.add_argument("height",type=int)
    cli.add_argument("out",type=Path,help="new directory for every tree mask and the summary")
    a=cli.parse_args()
    try:
        rows,summary=census(a.width,a.height)
        a.out.mkdir(parents=True,exist_ok=False)
        with (a.out/"trees.csv").open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n");w.writeheader();w.writerows(rows)
        (a.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    except (ValueError,OSError) as exc:cli.error(str(exc))


if __name__=="__main__":main()
