"""Exact unordered Fitch parsimony for small manuscript collations (stdlib)."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import sys
from typing import TextIO

from reconstruction import describe_reconstruction, reconstruct


@dataclass(frozen=True)
class Site:
    name: str
    cells: tuple[str, ...]
    masks: tuple[int, ...]
    alphabet: tuple[str, ...]


@dataclass(frozen=True)
class Matrix:
    names: tuple[str, ...]
    sites: tuple[Site, ...]


def read_matrix(stream: TextIO) -> Matrix:
    reader = csv.reader(stream, strict=True)
    header = next(reader, None)
    if not header or header[0].lstrip("\ufeff").strip() != "site":
        raise ValueError("首格需为 site，后接 3–7 个见证代号")
    names = [s.strip() for s in header[1:]]
    if not 3 <= len(names) <= 7:
        raise ValueError("支持 3–7 个见证")
    if any(not s or not s.isprintable() for s in names) or len(set(names)) != len(names):
        raise ValueError("见证代号必须非空、可打印且唯一")
    order = sorted(range(len(names)), key=names.__getitem__)
    sites = []
    used = set()
    for row in reader:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError(f"CSV 第 {reader.line_num} 行列数为 {len(row)}，预期 {len(header)}")
        label = row[0].strip()
        if not label or not label.isprintable() or label in used:
            raise ValueError(f"CSV 第 {reader.line_num} 行位点名必须非空、可打印且唯一")
        used.add(label)
        cells = tuple(row[i + 1].strip() for i in order)
        options = []
        for i, cell in enumerate(cells):
            if cell == "?":
                options.append(None)
                continue
            parts = [part.strip() for part in cell.split("|")]
            if any(not part or not part.isprintable() or part == "?" for part in parts):
                raise ValueError(f"位点 {label}，见证 {names[order[i]]} 的读法无效。缺文填 ?，歧义用 | 分隔")
            if len(set(parts)) != len(parts):
                raise ValueError(f"位点 {label}，见证 {names[order[i]]} 的备选读法重复")
            options.append(parts)
        alphabet = sorted({v for group in options if group is not None for v in group})
        bits = {v: 1 << i for i, v in enumerate(alphabet)}
        # A wholly missing site still has a possible (unobserved) shared state.
        full = (1 << len(alphabet)) - 1 or 1
        masks = tuple(full if group is None else sum(bits[v] for v in group) for group in options)
        sites.append(Site(label, cells, masks, tuple(alphabet)))
    if not sites:
        raise ValueError("至少需要一个位点")
    return Matrix(tuple(names[i] for i in order), tuple(sites))


def topologies(n):
    """Nonnegative leaves and negative internal vertices. Insert each labelled tip once."""
    pool = [((-1, 0), (-1, 1), (-1, 2))]
    for tip in range(3, n):
        vertex = 1 - tip
        next_pool = []
        for edges in pool:
            for i, (a, b) in enumerate(edges):
                next_pool.append(edges[:i] + edges[i + 1:] + ((a, vertex), (b, vertex), (tip, vertex)))
        pool = next_pool
    return pool


def newick_name(name):
    return "'" + name.replace("'", "''") + "'"


@dataclass(frozen=True)
class Tree:
    newick: str
    splits: tuple[tuple[int, ...], ...]
    steps: tuple[tuple[int, int], ...]
    edges: tuple[tuple[int, int], ...]


def prepare_tree(edges, names):
    """Root the calculation temporarily on the edge of the first labelled tip."""
    adjacent = {}
    for a, b in edges:
        adjacent.setdefault(a, []).append(b)
        adjacent.setdefault(b, []).append(a)
    tip_ids = set(range(len(names)))
    steps, splits = [], []

    def walk(v, parent):
        if v >= 0:
            return v, {v}, newick_name(names[v])
        kids = [w for w in adjacent[v] if w != parent]
        left, right = sorted((walk(k, v) for k in kids), key=lambda item: min(item[1]))
        lt, a, ltxt = left
        rt, b, rtxt = right
        steps.append((lt, rt))
        index = len(names) + len(steps) - 1
        side = a | b
        other = tip_ids - side
        if len(other) >= 2:
            sides = [tuple(sorted(side)), tuple(sorted(other))]
            splits.append(min(sides, key=lambda s: (len(s), s)))
        return index, side, "(" + ltxt + "," + rtxt + ")"

    inner = adjacent[0][0]
    branches = sorted((walk(k, inner) for k in adjacent[inner] if k != 0), key=lambda t: min(t[1]))
    (a, _, text_a), (b, _, text_b) = branches
    steps.append((a, b))
    steps.append((0, len(names) + len(steps) - 1))
    newick = f"({newick_name(names[0])},{text_a},{text_b});"
    return Tree(newick, tuple(sorted(splits)), tuple(steps), tuple(edges))


def site_cost(tree, masks):
    states = list(masks)
    cost = 0
    for a, b in tree.steps:
        shared = states[a] & states[b]
        if shared:
            states.append(shared)
        else:
            states.append(states[a] | states[b])
            cost += 1
    return cost


def ordered_trees(names):
    return sorted((prepare_tree(edges, names) for edges in topologies(len(names))), key=lambda t: t.splits)


def analyze(matrix):
    names, sites = matrix.names, matrix.sites
    trees = ordered_trees(names)
    split_keys = sorted({s for tree in trees for s in tree.splits})
    split_ids = {k: f"S{i:02}" for i, k in enumerate(split_keys, 1)}
    ids = [f"T{i:03}" for i in range(1, len(trees) + 1)]
    tree_splits = [tuple(split_ids[s] for s in t.splits) for t in trees]
    columns = [[site_cost(tree, site.masks) for tree in trees] for site in sites]
    totals = [sum(row) for row in zip(*columns)]
    best = min(totals)
    wins = [i for i, total in enumerate(totals) if total == best]

    def frequencies(winners):
        return Counter(s for i in winners for s in tree_splits[i])

    counts = frequencies(wins)
    strict = sorted(s for s, c in counts.items() if c == len(wins))
    sensitivity = []
    for site, costs in zip(sites, columns):
        reduced = [total - c for total, c in zip(totals, costs)]
        optimum = min(reduced)
        winners = [i for i, total in enumerate(reduced) if total == optimum]
        freq = frequencies(winners)
        stable = sorted(s for s, c in freq.items() if c == len(winners))
        sensitivity.append({"omitted": site.name, "score": optimum, "trees": [ids[i] for i in winners],
                            "strict": stable, "lost": sorted(set(strict) - set(stable)),
                            "gained": sorted(set(stable) - set(strict))})

    splits = []
    for key in split_keys:
        sid = split_ids[key]
        if sid not in counts:  # still give every candidate edge an unambiguous ID
            margins = None
        else:
            with_split = [i for i, s in enumerate(tree_splits) if sid in s]
            without = [i for i, s in enumerate(tree_splits) if sid not in s]
            margins = [min(col[i] for i in without) - min(col[i] for i in with_split) for col in columns]
        splits.append({"id": sid, "left": [names[i] for i in key],
                       "right": [name for i, name in enumerate(names) if i not in key],
                       "optimum_count": counts[sid], "site_margins": margins})

    return {
        "model": "unrooted, unordered, symmetric unit changes; equal site weights",
        "witnesses": list(names),
        "sites": [{"id": s.name, "cells": list(s.cells), "alphabet": list(s.alphabet)} for s in sites],
        "tree_count": len(trees), "best_score": best, "optimal": [ids[i] for i in wins],
        "strict": strict, "splits": splits, "leave_one_out": sensitivity,
        "trees": [{"id": ids[i], "newick": tree.newick, "score": totals[i],
                   "site_costs": [col[i] for col in columns], "splits": list(tree_splits[i])}
                  for i, tree in enumerate(trees)],
    }


def tree_list(ids):
    """Use inclusive ranges for long consecutive runs of stable T identifiers."""
    result = []
    start = end = ids[0]
    for item in ids[1:] + [None]:
        if item and int(item[1:]) == int(end[1:]) + 1:
            end = item
            continue
        result.append(start if start == end else f"{start}–{end}")
        start = end = item
    return "、".join(result)


def readable(report):
    sites = [s["id"] for s in report["sites"]]
    optimal = set(report["optimal"])
    lines = ["抄本枝谱  /  Witness Bough", "",
             f"{len(report['witnesses'])} 本见证 · {len(sites)} 处校勘 · {report['tree_count']} 棵无根候选",
             f"最少 {report['best_score']} 次变化，共 {len(optimal)} 棵最优树。",
             "严格共识分割  " + ("、".join(report["strict"]) or "无"), "",
             "一　最优树与逐位变化数", "位点顺序  " + " / ".join(sites)]
    for tree in report["trees"]:
        if tree["id"] in optimal:
            lines.append(f"{tree['id']}  {tree['newick']}  逐位 {tree['site_costs']}")
    winners = [tree for tree in report["trees"] if tree["id"] in optimal]
    lines.extend(["", "二　逐处核对见证的读法",
                  "? 表示原文缺损，| 分隔择一的备选读法，∅ 表示确知省文。"])
    if len(winners) > 1:
        lines.append("这些树全篇总变化数并列；个别位点仍可由不同的树解释得更省。")
    for i, site in enumerate(report["sites"]):
        groups = {}
        for name, cell in zip(report["witnesses"], site["cells"]):
            groups.setdefault(cell, []).append(name)
        readings = "　".join(f"「{cell}」{'、'.join(group)}" for cell, group in groups.items())
        lines.append(f"{site['id']}　{readings}")
        costs = {}
        for tree in winners:
            costs.setdefault(tree["site_costs"][i], []).append(tree["id"])
        if len(costs) > 1:
            lines.append("  此处变化　" + "　".join(f"{tree_list(ids)} {cost} 步" for cost, ids in sorted(costs.items())))
    lines.extend(["", "三　内部边在最优树中的频数",
                  "末列为逐位分差（无此边的最低分 减 有此边的最低分），正值支持此边。"])
    for split in report["splits"]:
        if split["optimum_count"]:
            side = "、".join(split["left"]) + "  |  " + "、".join(split["right"])
            lines.append(f"{split['id']}  {side}   {split['optimum_count']}/{len(optimal)}   {split['site_margins']}")
    if not report["splits"]:
        lines.append("三叶无内部边。")
    lines.extend(["", "四　分别删去一个位点后，重新在全部树中取最小值"])
    for row in report["leave_one_out"]:
        stable = "、".join(row["strict"]) or "无"
        lines.append(f"删 {row['omitted']}　{row['score']} 步 / {len(row['trees'])} 树　赢家 {tree_list(row['trees'])}　严格共识 {stable}")
    new_ids = set(s for row in report["leave_one_out"] for s in row["gained"])
    for split in report["splits"]:
        if split["id"] in new_ids and not split["optimum_count"]:
            lines.append(f"{split['id']}  {'、'.join(split['left'])}  |  {'、'.join(split['right'])}")
    lines.extend(["", "频数的分母是本矩阵的最优拓扑数。无根分割表示两组见证之间的一条边。",
                  "借抄、同形异变与年代顺序仍需结合文本和抄本材料判断。"])
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="比较 3–7 本见证抄本的全部无根简约树；用 - 从标准输入读取 UTF-8 CSV。")
    parser.add_argument("matrix", help="异文 CSV 路径或 -")
    parser.add_argument("-f", "--format", choices=("report", "json", "newick"), default="report",
                        help="report 为中文报告，json 含全部候选树，newick 每行一棵最优树")
    parser.add_argument("--tree", help="重建的候选树编号，例如 T003")
    parser.add_argument("--site", help="重建的完整位点名，例如 '02 行人'")
    parser.add_argument("--limit", type=int, help="最多展示的重建方案数，默认 3；总数与边计数均精确")
    args = parser.parse_args(argv)
    if (args.tree is None) != (args.site is None):
        parser.error("--tree 与 --site 需同时给出")
    if args.limit is not None and (args.tree is None or args.limit < 1):
        parser.error("--limit 需用于指定树和位点的重建，取正整数")
    if args.tree is not None and args.format == "newick":
        parser.error("逐位重建请使用 report 或 json 格式")
    try:
        data = sys.stdin.buffer.read() if args.matrix == "-" else Path(args.matrix).read_bytes()
        matrix = read_matrix(io.StringIO(data.decode("utf-8-sig"), newline=""))
        if args.tree is None:
            result = analyze(matrix)
        else:
            trees = ordered_trees(matrix.names)
            by_id = {f"T{i:03}": tree for i, tree in enumerate(trees, 1)}
            if args.tree not in by_id:
                raise ValueError(f"未知树号 {args.tree}；可用 T001 至 T{len(trees):03}")
            site = next((s for s in matrix.sites if s.name == args.site), None)
            if site is None:
                raise ValueError(f"未知位点 {args.site}；请输入 CSV 中完整的位点名")
            tree = by_id[args.tree]
            result = reconstruct(tree, matrix.names, site, args.tree, args.limit or 3)
            if result["score"] != site_cost(tree, site.masks):
                raise RuntimeError("重建与 Fitch 位点计分不一致")
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"无法分析：{exc}\n")
    result["input_sha256"] = hashlib.sha256(data).hexdigest()
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.format == "newick":
        winners = set(result["optimal"])
        for tree in result["trees"]:
            if tree["id"] in winners:
                print(tree["newick"])
    elif args.tree is not None:
        print(describe_reconstruction(result), end="")
    else:
        print(readable(result), end="")


if __name__ == "__main__":
    main()
