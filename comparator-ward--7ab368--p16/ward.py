"""Finite comparator-network repair puzzles. A wire's bitset contains all input rows."""
import argparse
import hashlib
from functools import lru_cache
import itertools
import json
import math
import os
import tempfile
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    path = Path(path)
    require(path.stat().st_size <= 512_000, "文件过大")
    return json.loads(path.read_text(encoding="utf-8"))


def gate(pair, n):
    require(isinstance(pair, list) and len(pair) == 2 and
            all(type(x) is int for x in pair) and 0 <= pair[0] < pair[1] < n,
            "端点必须为递增且不越界的整数线号")
    return pair


def validate_layers(layers, n):
    for layer in layers:
        occupied = set()
        for a, b in layer:
            require(a not in occupied and b not in occupied, "同层线路冲突")
            occupied.update((a, b))


def puzzle(path):
    p = read(path)
    require(isinstance(p, dict) and isinstance(p.get("title"), str), "缺少题名")
    n, layers, slots, budget = (p.get(k) for k in ("wires", "layers", "slots", "budget"))
    require(type(n) is int and 2 <= n <= 10, "线数需为2至10")
    require(isinstance(layers, list) and 1 <= len(layers) <= 32, "层数需为1至32")
    for layer in layers:
        require(isinstance(layer, list), "无效层")
        for pair in layer:
            gate(pair, n)
    require(isinstance(slots, dict) and len(slots) <= 8, "最多八个维修槽")
    require(type(budget) is int and 0 <= budget <= len(slots), "预算无效")
    for name, slot in slots.items():
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,11}", name) and isinstance(slot,dict), "槽名无效")
        depth = slot.get("layer")
        require(type(depth) is int and 0 <= depth < len(layers), "维修层越界")
        choices = slot.get("choices")
        require(isinstance(choices, list) and 1 <= len(choices) <= 12, "选项数无效")
        for pair in choices:
            if pair is not None:
                gate(pair, n)
        require(len({str(x) for x in choices}) == len(choices), "重复选项")
    require(math.prod(len(s["choices"]) for s in slots.values()) <= 8192, "超出8192种候选上限")
    materialize(p, {})
    return p


def materialize(p, choices):
    require(isinstance(choices, dict) and choices.keys() <= p["slots"].keys(), "未知维修槽")
    layers = [list(layer) for layer in p["layers"]]
    for name, slot in p["slots"].items():
        idx = choices.get(name, 0)
        require(type(idx) is int and 0 <= idx < len(slot["choices"]), "选项越界")
        pair = slot["choices"][idx]
        if pair is not None:
            layers[slot["layer"]].append(pair)
    validate_layers(layers, p["wires"])
    return layers


def trace(row, layers):
    history = [list(row)]
    for layer in layers:
        nxt = list(history[-1])
        for a, b in layer:
            nxt[a], nxt[b] = sorted((nxt[a], nxt[b]))
        history.append(nxt)
    return history


@lru_cache(maxsize=9)
def binary_columns(n):
    return tuple(sum(1 << i for i in range(1 << n) if (i >> j) & 1)
                 for j in reversed(range(n)))


def inspect(n, layers):
    count = 1 << n
    wires = list(binary_columns(n))
    for layer in layers:
        for a,b in layer:
            wires[a], wires[b] = wires[a] & wires[b], wires[a] | wires[b]
    failures = 0
    for left,right in zip(wires, wires[1:]):
        failures |= left & ~right
    first = (failures & -failures).bit_length()-1
    return {"inputs":count, "failed":failures.bit_count(),
            "first_witness":format(first,f"0{n}b") if failures else None}


def parse_input(text, n):
    if re.fullmatch("[01]+", text) and len(text) == n:
        return list(map(Decimal, text))
    parts = text.split(",")
    require(len(parts) == n and all(0 < len(x) <= 64 for x in parts), "输入数量或字长有误")
    row = [Decimal(x) for x in parts]
    require(all(x.is_finite() for x in row), "请输入有限数值")
    return row


def show_trace(p, value):
    row = parse_input(value, p["wires"])
    history = trace(row, materialize(p, {}))
    end = history[-1]
    witness = None
    for a,b in zip(end, end[1:]):
        if a > b:
            mask = "".join("1" if x > b else "0" for x in row)
            witness = {"input":mask, "threshold":str(b), "rule":">"}
            break
    return {"layers":[list(map(str,r)) for r in history], "output":list(map(str,end)),
            "binary_witness":witness}


def digest(value):
    s = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",",":"))
    return hashlib.sha256(s.encode()).hexdigest()


def certificate(p, value, changes):
    require(re.fullmatch("[01]{%d}" % p["wires"],value), "需要二值故障见证")
    origin = trace(list(map(int,value)), materialize(p,{}))
    require(origin[-1] != sorted(origin[-1]), "见证未触发旧网络故障")
    require(sum(i != 0 for i in changes.values()) <= p["budget"], "超出维修预算")
    layers = materialize(p,changes)
    result = inspect(p["wires"], layers)
    require(result["failed"] == 0, "修后仍有反例 "+str(result["first_witness"]))
    return {"schema":"ward-certificate/1", "puzzle_sha256":digest(p), "witness":value,
            "changes":changes, "before":origin,
            "repaired":{"layers":layers, "trace":trace(list(map(int,value)),layers),
                        "verification":result}}


def assignments(p):
    slots = list(p["slots"])
    for indices in itertools.product(*(range(len(p["slots"][k]["choices"])) for k in slots)):
        yield {k:i for k,i in zip(slots,indices) if i}


def solve(p, explain=False):
    counts = dict(enumerated=0, over_budget=0, conflicts=0, solutions=0)
    best, opt = None, []
    closest, extra = None, None
    by_edits = {}
    for changes in assignments(p):
        edits = len(changes)
        in_budget = edits <= p["budget"]
        counts["enumerated"] += 1
        if not in_budget:
            counts["over_budget"] += 1
            if not explain:
                continue
        try:
            layers = materialize(p,changes)
        except ValueError:
            if in_budget:
                counts["conflicts"] += 1
            continue
        check = inspect(p["wires"],layers)
        if explain:
            level = by_edits.setdefault(edits, {"legal_assignments":0, "repairs":0})
            level["legal_assignments"] += 1
            if check["failed"] == 0:
                level["repairs"] += 1
                if extra is None or edits < len(extra):
                    extra = changes
            if in_budget:
                score = (check["failed"], edits)
                if closest is None or score < closest[0]:
                    closest = (score, changes, layers, check)
        if in_budget and check["failed"] == 0:
            counts["solutions"] += 1
            if best is None or edits < best:
                best, opt = edits, []
            if edits == best:
                opt.append(changes)
    result = dict(counts, minimum_edits=best, minimum_choices=opt)
    if explain:
        _, changes, layers, check = closest
        witness = check["first_witness"]
        result["diagnosis"] = {
            "closest_within_budget":{"changes":changes, **check,
                "counterexample_trace":trace(list(map(int,witness)),layers) if witness else None},
            "by_edits":by_edits,
            "minimum_budget_for_given_slots":len(extra) if extra is not None else None,
            "extra_budget_required":max(0,len(extra)-p["budget"]) if extra is not None else None,
            "example_with_adequate_budget":extra,
        }
    return result


def save_ticket(path, document):
    """Publish a fully written file without replacing an existing file or alias."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".ward-", delete=False) as f:
            temporary = Path(f.name)
            json.dump(document, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as exc:
            raise ValueError("保存路径已占用，请另选新文件") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description="比较器修理间 · 查看、跟踪、提交修线和验票")
    sub = ap.add_subparsers(dest="action", required=True)
    for action in ("inspect","trace","submit","verify","solve","diagnose"):
        parser = sub.add_parser(action)
        parser.add_argument("puzzle")
        if action in ("trace","submit"):
            parser.add_argument("input")
        if action=="submit":
            parser.add_argument("changes", nargs="*")
            parser.add_argument("--save", type=Path)
        if action=="verify":
            parser.add_argument("certificate")
    args = ap.parse_args()
    p = puzzle(args.puzzle)
    if args.action == "inspect":
        result = dict(inspect(p["wires"],materialize(p,{})), title=p["title"], layers=materialize(p,{}),
                      budget=p["budget"], slots=p["slots"])
    elif args.action == "trace":
        result = show_trace(p,args.input)
    elif args.action in ("solve","diagnose"):
        result = solve(p, explain=args.action=="diagnose")
    elif args.action == "verify":
        old = read(args.certificate)
        require(isinstance(old,dict), "无效证书")
        expected = certificate(p,old["witness"],old["changes"])
        require(digest(expected)==digest(old), "重算与存档不一致")
        result = {"verified":True, "certificate_sha256":digest(old)}
    else:
        changes = {}
        for item in args.changes:
            name, num = item.split("=")
            require(name not in changes, "槽位重复")
            changes[name] = int(num)
        result = certificate(p,args.input,changes)
        if args.save:
            save_ticket(args.save, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, InvalidOperation) as exc:
        sys.exit(print("输入错误 · "+str(exc), file=sys.stderr) or 2)

