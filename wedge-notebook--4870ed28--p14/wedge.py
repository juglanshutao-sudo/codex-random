"""Sparse rational exterior algebra, with a ledger for every intermediate sum."""
from fractions import Fraction
import re

MAX_DIM = 8
MAX_EVENTS = 50000


def fraction(value):
    if type(value) is int:
        return Fraction(value)
    if isinstance(value, str) and re.fullmatch(r'[+-]?[0-9]+(?:/[0-9]+)?', value):
        try:
            return Fraction(value)
        except ZeroDivisionError:
            pass
    raise ValueError(f"系数应为整数或分母非零的有理数字符串，收到 {value!r}")


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("名称须为非空字符串")
    return value


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def blade(mask, basis):
    return [basis[i] for i in indices(mask)]


def pack(form, basis):
    return [[str(q), blade(m, basis)] for m, q in sorted(form.items(),
            key=lambda item: (item[0].bit_count(), tuple(indices(item[0]))))]


def join(left, right):
    common = left & right
    inversions = sum((left >> (i + 1)).bit_count() for i in indices(right))
    return common, inversions


class Journal:
    def __init__(self):
        self.count = 0
        self.events = []

    def write(self, **details):
        self.count += 1
        if self.count > MAX_EVENTS:
            raise ValueError(f"算本超过 {MAX_EVENTS} 条轨迹，请减少基片或拆分算本")
        self.events.append(details)


def deposit(result, mask, value, basis, journal, **details):
    before = result.get(mask, Fraction(0))
    after = before + value
    if after:
        result[mask] = after
    else:
        result.pop(mask, None)
    journal.write(**details, blade=blade(mask, basis), delta=str(value),
                  before=str(before), after=str(after))


def wedge(left, right, basis, journal, stage):
    out = {}
    for a, v in sorted(left.items()):
        for b, w in sorted(right.items()):
            common, swaps = join(a, b)
            origin = [[str(v), blade(a, basis)], [str(w), blade(b, basis)]]
            if common:
                journal.write(stage=stage, factors=origin, repeated=blade(common, basis))
            else:
                deposit(out, a | b, (-1)**swaps * v * w, basis, journal,
                        stage=stage, factors=origin, inversions=swaps)
    return out


def literal(terms, basis, journal):
    if not isinstance(terms, list):
        raise ValueError("terms 应为 [系数, 基名数组] 的数组")
    out = {}
    for i, term in enumerate(terms):
        if not isinstance(term, list) or len(term) != 2 or not isinstance(term[1], list):
            raise ValueError("每一项形如 [系数, 基名数组]")
        q, names = fraction(term[0]), term[1]
        mask, swaps, common = 0, 0, 0
        for name in names:
            if name not in basis:
                raise ValueError(f"此空间没有基 {name!r}")
            bit = 1 << basis.index(name)
            duplicate, inversions = join(mask, bit)
            common |= duplicate
            swaps += inversions
            mask |= bit
        details = dict(stage=f"term[{i}]", raw=term)
        if common:
            journal.write(**details, repeated=blade(common, basis))
        else:
            deposit(out, mask, (-1)**swaps * q, basis, journal, **details, inversions=swaps)
    return out


def pullback(form, matrix, domain, target, journal):
    result = {}
    for mask, coeff in sorted(form.items()):
        current = {0: coeff}
        origin = blade(mask, target)
        for row in indices(mask):
            image = {1 << j: v for j, v in enumerate(matrix[row]) if v}
            stage = {"origin": origin, "substitute": target[row]}
            if not image:
                journal.write(stage=stage, zero_row=True)
            current = wedge(current, image, domain, journal, stage)
            if not current:
                break
        for m, q in sorted(current.items()):
            deposit(result, m, q, domain, journal, stage={"collect": origin})
    return result


def mapping(obj, what):
    if not isinstance(obj, dict):
        raise ValueError(f"{what} 应为对象")
    return obj


def run(book):
    mapping(book, "算本")
    spaces = mapping(book["spaces"], "spaces")
    maps = mapping(book.get("maps", {}), "maps")
    for name, basis in spaces.items():
        label(name)
        if not isinstance(basis, list) or len(basis) > MAX_DIM:
            raise ValueError(f"{name} 应列出 0 至 {MAX_DIM} 个基名")
        if len({label(k) for k in basis}) != len(basis):
            raise ValueError(f"{name} 的基名有重复")
    matrices = {}
    for name, spec in maps.items():
        mapping(spec, name)
        domain, target = spaces[label(spec["from"])], spaces[label(spec["to"])]
        rows = spec["matrix"]
        if (not isinstance(rows, list) or len(rows) != len(target) or
                any(not isinstance(r, list) or len(r) != len(domain) for r in rows)):
            raise ValueError(f"{name} 需要 {len(target)}×{len(domain)} 矩阵")
        matrices[name] = [[fraction(q) for q in r] for r in rows]
    if not isinstance(book["cells"], list):
        raise ValueError("cells 应为数组")
    report = {"format": "wedge-notebook/1", "title": book.get("title", ""), "cells": []}
    journal = Journal()
    values = {}
    for idx, cell in enumerate(book["cells"]):
        mapping(cell, f"cells[{idx}]")
        try:
            name, op = label(cell["id"]), label(cell["op"])
            if name in values:
                raise ValueError(f"重复单元名 {name}")
            journal.events = []
            if op == "form":
                space = label(cell["space"])
                result = literal(cell["terms"], spaces[space], journal)
            elif op in ("wedge", "add"):
                space, left = values[label(cell["left"])]
                other, right = values[label(cell["right"])]
                if space != other:
                    raise ValueError(f"空间不同 {space} 与 {other}")
                if op == "wedge":
                    result = wedge(left, right, spaces[space], journal, "wedge")
                else:
                    result = {}
                    for key, form in (("left", left), ("right", right)):
                        for m, q in sorted(form.items()):
                            deposit(result, m, q, spaces[space], journal, stage=key)
            elif op in ("grade", "pullback"):
                space, form = values[label(cell["input"])]
                if op == "grade":
                    k = cell["degree"]
                    if type(k) is not int or k < 0:
                        raise ValueError("degree 应为非负整数")
                    result = {m: q for m, q in form.items() if m.bit_count() == k}
                    for m, q in sorted(form.items()):
                        journal.write(stage="grade", blade=blade(m, spaces[space]),
                                      coefficient=str(q), keep=(m in result))
                else:
                    key = label(cell["map"])
                    spec = maps[key]
                    if space != spec["to"]:
                        raise ValueError(f"{key} 只能拉回 {spec['to']} 中的形式，收到 {space}")
                    source = spec["from"]
                    result = pullback(form, matrices[key], spaces[source], spaces[space], journal)
                    space = source
            else:
                raise ValueError(f"未知操作 {op!r}")
            values[name] = (space, result)
            report["cells"].append(dict(id=name, op=op, space=space,
                                        terms=pack(result, spaces[space]), trace=journal.events))
        except (ValueError, KeyError) as exc:
            raise ValueError(f"cells[{idx}] {cell.get('id', '?')}: {exc}") from exc
    return report
