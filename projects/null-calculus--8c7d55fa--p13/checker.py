"""Finite-domain model checking. Row order defines the canonical first witness."""
from itertools import product
from math import prod
import sqlite3

from evaluator import evaluate, explain
from grammar import InputError, KEYWORDS, NAME, Parser, value_type
from logic import Truth
from oracle import Oracle


def prepare_domains(domains):
    if not isinstance(domains, dict) or len(domains) > 32:
        raise InputError("domains 须为含至多 32 列的对象")
    prepared = {}
    kinds = {}
    for raw_name, values in domains.items():
        if not NAME.fullmatch(raw_name) or raw_name.upper() in KEYWORDS:
            raise InputError(f"列名无效：{raw_name!r}")
        name = raw_name.lower()
        if name in prepared:
            raise InputError(f"列名重复：{name}")
        if not isinstance(values, list) or not values:
            raise InputError(f"{name} 须为至少含一个值的列表")
        types = {value_type(v) for v in values} - {None}
        if len(types) > 1:
            raise InputError(f"{name} 混合了整数和文本")
        kinds[name] = next(iter(types), None)
        if len(values) != len(set(values)):
            raise InputError(f"{name} 的域含重复值")
        prepared[name] = sorted(values, key=lambda v: (v is not None, v))
    return dict(sorted(prepared.items())), kinds


def check(case, *, verify=False, max_rows=50000):
    if not isinstance(case, dict) or not {"domains", "left", "right"} <= case.keys():
        raise InputError("案例须提供 domains、left 和 right")
    unknown = case.keys() - {"title", "domains", "left", "right", "assume"}
    if unknown:
        raise InputError(f"未知案例字段：{', '.join(sorted(unknown))}")
    if "title" in case and not isinstance(case["title"], str):
        raise InputError("title 须为字符串")
    if not 1 <= max_rows <= 1000000:
        raise InputError("--max-rows 范围为 1 到 1000000")
    domains, kinds = prepare_domains(case["domains"])
    count = prod(map(len, domains.values()))
    if count > max_rows:
        raise InputError(f"声明域共 {count} 行，超过 --max-rows {max_rows}；本次未检验")
    names = list(domains)
    sides = ["left", "right"]
    roots = []
    fields = sides + (["assume"] if "assume" in case else [])
    for side in fields:
        try:
            roots.append(Parser(case[side], kinds).parse())
        except InputError as exc:
            raise InputError(f"{side}：{exc}") from exc
    oracle = Oracle(names, roots) if verify else None
    matrix = {a.value: {b.value: 0 for b in Truth} for a in Truth}
    results = {key: {"equivalent": True, "difference_rows": 0, "witness": None}
               for key in ("expression", "where")}
    context_counts = {t: 0 for t in Truth}
    try:
        for index, values in enumerate(product(*domains.values()), 1):
            row = dict(zip(names, values))
            evaluated = [evaluate(root, row) for root in roots]
            if oracle:
                oracle.check(row, evaluated)
            context = evaluated[2] if "assume" in case else Truth.T
            context_counts[context] += 1
            if context is not Truth.T:
                continue
            left, right = evaluated[:2]
            matrix[left.value][right.value] += 1
            for key, differs in (("expression", left != right),
                                 ("where", (left is Truth.T) != (right is Truth.T))):
                if not differs:
                    continue
                result = results[key]
                result["difference_rows"] += 1
                if result["witness"] is None:
                    result["equivalent"] = False
                    result["witness"] = {"index": index, "row": row, "left": left.value,
                                         "right": right.value, "left_kept": left is Truth.T,
                                         "right_kept": right is Truth.T,
                                         "traces": {side: explain(root, row, case[side])[1]
                                                    for side, root in zip(sides, roots)}}
    finally:
        if oracle:
            oracle.close()
    eligible = context_counts[Truth.T]
    if eligible == 0:
        for result in results.values():
            result["equivalent"] = None
    return {"title": case.get("title", ""), "domains": domains, "predicates": {s: case[s] for s in sides},
            "domain_rows": count, "examined_rows": eligible,
            "context": {"predicate": case.get("assume"),
                        **{v.value.lower(): n for v, n in context_counts.items()}},
            **results, "joint_counts": matrix,
            "sqlite": {"version": sqlite3.sqlite_version, "checked_rows": count} if verify else None}
