"""A finite declarative interpreter for a subset of CLOS standard method combination."""
import argparse
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

GROUPS = ("around", "before", "primary", "after")
RECORD_FORMAT = "method-quartet/1"


class Diagnostic(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def require(condition, code, detail):
    if not condition:
        raise Diagnostic(code, detail)


def is_name(value):
    return isinstance(value, str) and bool(value.strip())


def fields(obj, names, location):
    require(isinstance(obj, dict) and set(obj) == set(names), "shape",
            f"{location} expects fields {', '.join(names)}")


def check_tree(tree, param):
    require(isinstance(tree, dict) and tree, "class-tree", f"{param} expects a class tree")
    for child, parent in tree.items():
        require(is_name(child) and (parent is None or is_name(parent) and parent in tree),
                "unknown-parent", f"{param}: {child!r} has invalid parent {parent!r}")
    done = set()
    for child in tree:
        path = {}
        cursor = child
        while cursor is not None and cursor not in done:
            if cursor in path:
                cycle = list(path)[path[cursor]:] + [cursor]
                raise Diagnostic("class-cycle", f"{param}: {' -> '.join(cycle)}")
            path[cursor] = len(path)
            cursor = tree[cursor]
        done.update(path)
    require(sum(parent is None for parent in tree.values()) == 1,
            "class-root", f"{param} requires exactly one root with parent null")


def check_body(method):
    body = method["body"]
    name = method["id"]
    require(isinstance(body, list), "body", f"{name}: body must be an array")
    has_next = False
    for index, instruction in enumerate(body):
        where = f"{name}.body[{index}]"
        require(isinstance(instruction, dict) and len(instruction) == 1, "instruction", where)
        op, arg = next(iter(instruction.items()))
        if op in ("record", "value"):
            require(isinstance(arg, str), "instruction", f"{where}: {op} expects a string")
        elif op == "wrap":
            require(isinstance(arg, list) and len(arg) == 2 and all(isinstance(x, str) for x in arg),
                    "instruction", f"{where}: wrap expects [prefix, suffix]")
        elif op == "next":
            require(arg is True, "next-arguments", f"{where}: next expects true (original arguments)")
            require(method["group"] in ("around", "primary"), "next-qualifier",
                    f"{where}: next is unavailable in {method['group']}")
            require(not has_next, "repeated-next", f"{where}: only one next is supported per body")
            has_next = True
        else:
            raise Diagnostic("instruction", f"{where}: unknown instruction {op!r}")


def validate(spec):
    fields(spec, ("generic", "parameters", "order", "methods", "args"), "declaration")
    require(is_name(spec["generic"]), "name", "generic expects a nonempty name")
    params = spec["parameters"]
    require(isinstance(params, list) and params, "parameters", "expected a nonempty parameter array")
    names = []
    trees = []
    for param in params:
        fields(param, ("name", "classes"), "parameter")
        name = param["name"]
        require(is_name(name) and name not in names, "parameter-name", f"invalid or repeated name {name!r}")
        check_tree(param["classes"], name)
        names.append(name)
        trees.append(param["classes"])
    order = spec["order"]
    require(isinstance(order, list) and all(is_name(x) for x in order)
            and len(order) == len(names) and set(order) == set(names),
            "precedence-order", f"order must be a permutation of {names}")

    def check_tuple(items, label):
        require(isinstance(items, list) and len(items) == len(names), "arity",
                f"{label} requires {len(names)} class names in declaration order")
        for name, cls, tree in zip(names, items, trees):
            require(is_name(cls) and cls in tree, "unknown-class", f"{label}.{name}: unknown class {cls!r}")

    check_tuple(spec["args"], "args")
    require(isinstance(spec["methods"], list), "methods", "methods must be an array")
    signatures = {}
    ids = set()
    for method in spec["methods"]:
        fields(method, ("id", "group", "on", "body"), "method")
        name = method["id"]
        group = method["group"]
        require(is_name(name) and name not in ids, "method-id", f"invalid or repeated method id {name!r}")
        require(group in GROUPS, "qualifier", f"{name}: unknown qualifier {group!r}")
        ids.add(name)
        check_tuple(method["on"], name)
        signature = (group, *method["on"])
        require(signature not in signatures, "duplicate-signature",
                f"{name} and {signatures.get(signature)} share {signature}")
        signatures[signature] = name
        check_body(method)
    return names


def dispatch(spec, names):
    axes = []
    for param, actual in zip(spec["parameters"], spec["args"]):
        distance = {}
        while actual is not None:
            distance[actual] = len(distance)
            actual = param["classes"][actual]
        axes.append(distance)
    indices = [names.index(name) for name in spec["order"]]
    candidates = []
    groups = {group: [] for group in GROUPS}
    for method in spec["methods"]:
        distances = [axis.get(cls) for axis, cls in zip(axes, method["on"])]
        misses = [f"{name}: {actual} is not a subtype of {target}"
                  for name, actual, target, distance in zip(names, spec["args"], method["on"], distances)
                  if distance is None]
        rank = None if misses else [distances[i] for i in indices]
        row = dict(id=method["id"], group=method["group"], on=method["on"],
                   distances=distances, rank=rank, rejected=misses)
        candidates.append(row)
        if rank is not None:
            groups[method["group"]].append((rank, method))
    return candidates, {group: [method for _, method in sorted(rows, key=lambda x: x[0],
                                                               reverse=(group == "after"))]
                        for group, rows in groups.items()}


def execute(groups, events):
    def emit(event, method, depth, **payload):
        events.append(dict(event=event, method=method["id"], depth=depth, **payload))

    def body(group, index, depth):
        method = groups[group][index]
        emit("enter", method, depth)
        value = ""
        for instruction in method["body"]:
            op, arg = next(iter(instruction.items()))
            if op == "record":
                emit("record", method, depth, text=arg)
            elif op == "value":
                value = arg
            elif op == "wrap":
                value = arg[0] + value + arg[1]
            else:
                emit("next", method, depth)
                if index + 1 < len(groups[group]):
                    value = yield body(group, index + 1, depth + 1)
                elif group == "around":
                    value = yield core(depth + 1)
                else:
                    raise Diagnostic("no-next-method", f"{method['id']}: reached the last applicable primary")
        emit("return", method, depth, value=value)
        return value

    def core(depth):
        for index in range(len(groups["before"])):
            yield body("before", index, depth)
        result = yield body("primary", 0, depth)
        for index in range(len(groups["after"])):
            yield body("after", index, depth)
        return result

    require(any(groups.values()), "no-applicable-method", "no method matches the argument tuple")
    require(groups["primary"], "no-primary-method", "the effective method requires an applicable primary")
    # Each generator suspends exactly at a child call. The explicit stack permits deep next chains.
    stack = [body("around", 0, 0) if groups["around"] else core(0)]
    returned = None
    while stack:
        try:
            child = stack[-1].send(returned)
        except StopIteration as done:
            stack.pop()
            returned = done.value
        else:
            stack.append(child)
            returned = None
    return returned


def evaluate(spec):
    names = validate(spec)
    rows, groups = dispatch(spec, names)
    events = []
    report = dict(generic=spec["generic"], parameters=names, args=spec["args"], order=spec["order"],
                  candidates=rows, groups={key: [m["id"] for m in methods] for key, methods in groups.items()},
                  events=events)
    try:
        report["value"] = execute(groups, events)
        report["status"] = "returned"
    except Diagnostic as error:
        report.update(status="error", error={"code": error.code, "detail": str(error)})
    return report


def read_json(path):
    def distinct(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, "duplicate-key", f"JSON key {key!r} repeats")
            out[key] = value
        return out

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct)


def dumped(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2)


ABSENT = object()


def check_replay(recorded, recomputed, path="report"):
    """Locate the first mismatch without conflating bool, integer, null and absence."""
    if type(recorded) is type(recomputed):
        if isinstance(recorded, dict):
            for key in sorted(recorded.keys() | recomputed.keys()):
                suffix = "." + key if key.isidentifier() else "[" + json.dumps(key, ensure_ascii=False) + "]"
                check_replay(recorded.get(key, ABSENT), recomputed.get(key, ABSENT), path + suffix)
            return
        if isinstance(recorded, list):
            for index in range(max(len(recorded), len(recomputed))):
                left = recorded[index] if index < len(recorded) else ABSENT
                right = recomputed[index] if index < len(recomputed) else ABSENT
                check_replay(left, right, f"{path}[{index}]")
            return
        if recorded == recomputed:
            return

    def side(value):
        return {"present": False} if value is ABSENT else {"present": True, "value": value}

    def display(value):
        return "（缺失）" if value is ABSENT else json.dumps(value, ensure_ascii=False)

    detail = f"{path} · 存档 {display(recorded)} · 重算 {display(recomputed)}"
    error = Diagnostic("replay-mismatch", detail)
    error.difference = {"path": path, "recorded": side(recorded), "recomputed": side(recomputed)}
    raise error


def save_record(path, spec, report):
    payload = dumped(dict(format=RECORD_FORMAT, input=spec, report=report)) + "\n"
    stage = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            stage = Path(handle.name)
            handle.write(payload)
        stage.replace(path)
    finally:
        if stage is not None:
            stage.unlink(missing_ok=True)


def present(report):
    print(f"{report['generic']}({', '.join(report['args'])})   优先序 {' > '.join(report['order'])}")
    print("\n候选  距离依声明顺序；排序键依参数优先序，数值越小越具体")
    for row in report["candidates"]:
        reason = " / ".join(row["rejected"]) if row["rejected"] else f"排序键 {row['rank']}"
        print(f"  {row['id']} ({', '.join(row['on'])})  {row['distances']}  {reason}")
    print("\n各组次序  after 已按执行方向排列")
    for group, ordered in report["groups"].items():
        print(f"  {group:7} {' → '.join(ordered) or '∅'}")
    print("\n实际轨迹")
    for step, event in enumerate(report["events"], 1):
        suffix = event.get("text") if event["event"] == "record" else event.get("value")
        tail = "" if suffix is None else "  " + json.dumps(suffix, ensure_ascii=False)
        print(f"{step:3} {'  ' * event['depth']}{event['event']:6} {event['method']}{tail}")
    if report["status"] == "returned":
        print(f"\n返回 {json.dumps(report['value'], ensure_ascii=False)}")
    else:
        print(f"\n错误 {report['error']['code']}  {report['error']['detail']}")


def compare_orders(spec, order):
    first = evaluate(spec)
    second = evaluate(dict(spec, order=order))
    ranks = {row["id"]: dict(zip(first["parameters"], row["distances"]))
             for row in first["candidates"] if not row["rejected"]}
    moves = []
    for group in GROUPS:
        left = first["groups"][group]
        right = second["groups"][group]
        for index, (a, b) in enumerate(zip(left, right)):
            if a != b:
                # This is the first disagreement in execution order, including reversed after.
                def witness(precedence):
                    axis = next(p for p in precedence if ranks[a][p] != ranks[b][p])
                    return dict(parameter=axis, distances={a: ranks[a][axis], b: ranks[b][axis]})

                moves.append(dict(group=group, position=index + 1, original=a, alternate=b,
                                  original_reason=witness(first["order"]), alternate_reason=witness(order)))
                break

    def summary(report):
        result = {"order": report["order"], "status": report["status"],
                  "entered": [e["method"] for e in report["events"] if e["event"] == "enter"]}
        key = "value" if report["status"] == "returned" else "error"
        result[key] = report[key]
        return result

    return dict(generic=first["generic"], args=first["args"], original=summary(first),
                alternate=summary(second), first_changed_position=moves)


def present_comparison(result):
    print(f"{result['generic']}({', '.join(result['args'])})")
    for key, label in (("original", "原次序"), ("alternate", "新次序")):
        side = result[key]
        outcome = side.get("value") if side["status"] == "returned" else side["error"]["code"]
        print(f"\n{label} {' > '.join(side['order'])} · {side['status']} {json.dumps(outcome, ensure_ascii=False)}")
        print("  实际进入 " + (" → ".join(side["entered"]) or "∅"))
    moves = result["first_changed_position"]
    if not moves:
        print("\n各组次序相同")
    for move in moves:
        rule = "一般者先执行" if move["group"] == "after" else "具体者先执行"
        print(f"\n{move['group']} 第 {move['position']} 位 · {rule}")
        for label, key, reason in (("原次序", "original", "original_reason"), ("新次序", "alternate", "alternate_reason")):
            witness = move[reason]
            distances = ", ".join(f"{name}={value}" for name, value in witness["distances"].items())
            print(f"  {label} {move[key]} 在前。首个不同参数 {witness['parameter']} ({distances})")


def main(argv=None):
    cli = argparse.ArgumentParser(description="推演多参数分派与 CLOS 标准方法组合")
    subs = cli.add_subparsers(dest="command", required=True)
    run = subs.add_parser("run", help="解释一份可编辑的通用函数声明")
    run.add_argument("file", type=Path)
    run.add_argument("--order", nargs="+", metavar="PARAM", help="按参数名覆盖优先序")
    run.add_argument("--args", nargs="+", metavar="CLASS", help="按声明顺序覆盖实参")
    run.add_argument("--record", type=Path, help="保存含实参、声明和完整结果的 JSON 记录")
    compare = subs.add_parser("compare", help="保持实参不变，解释调换优先序后的首个组内分歧")
    compare.add_argument("file", type=Path)
    compare.add_argument("--order", required=True, nargs="+", metavar="PARAM", help="第二次调用的优先序")
    compare.add_argument("--args", nargs="+", metavar="CLASS", help="两侧共用的实参")
    replay = subs.add_parser("replay", help="重新解释记录中的输入并逐项核对结果")
    replay.add_argument("file", type=Path)
    for command in (run, replay, compare):
        command.add_argument("--json", action="store_true", help="以结构化 JSON 输出")
    args = cli.parse_args(argv)
    try:
        data = read_json(args.file)
        if args.command == "replay":
            fields(data, ("format", "input", "report"), "record")
            require(data["format"] == RECORD_FORMAT, "record-format", "unsupported record version")
            report = evaluate(data["input"])
            check_replay(data["report"], report)
            if not args.json:
                print("回放吻合 · 已重新执行嵌入的输入并核对完整结果\n")
        else:
            require(isinstance(data, dict), "shape", "declaration must be an object")
            if args.args is not None:
                data["args"] = args.args
            if args.command == "compare":
                comparison = compare_orders(data, args.order)
                if args.json:
                    print(dumped(comparison))
                else:
                    present_comparison(comparison)
                return 0
            if args.order is not None:
                data["order"] = args.order
            report = evaluate(data)
            if args.record:
                require(args.record.resolve() != args.file.resolve()
                        and not (args.record.exists() and args.record.samefile(args.file)),
                        "record-path", "record path must differ from input")
                save_record(args.record, data, report)
        if args.json:
            print(dumped(report))
        else:
            present(report)
        return int(args.command == "run" and report["status"] == "error")
    except (Diagnostic, OSError, ValueError, TypeError) as error:
        problem = {"code": getattr(error, "code", "input"), "detail": str(error)}
        if hasattr(error, "difference"):
            problem["difference"] = error.difference
        if args.json:
            print(dumped({"status": "error", "error": problem}))
        else:
            print(f"错误 {problem['code']}  {problem['detail']}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
