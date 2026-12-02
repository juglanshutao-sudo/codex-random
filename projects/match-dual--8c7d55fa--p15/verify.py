"""Standalone proof checker. Requires only this file and Python's standard library."""
import argparse
import hashlib
import json
import sys


FORMAT = "match-dual/1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(document, expected, name):
    require(isinstance(document, dict) and set(document) == set(expected),
            f"{name} 的字段必须恰为 {', '.join(sorted(expected))}")


def labels(values, name):
    require(isinstance(values, list), f"{name} 需要数组")
    for value in values:
        require(isinstance(value, str) and value.isprintable() and value == value.strip() and value,
                f"{name} 需要非空、可打印且首尾无空白的名称")
    require(len(values) == len(set(values)), f"{name} 包含重复名称")


def validate_instance(problem):
    fields(problem, ("tasks", "resources", "costs"), "实例")
    labels(problem["tasks"], "tasks")
    labels(problem["resources"], "resources")
    matrix = problem["costs"]
    require(isinstance(matrix, list) and len(matrix) == len(problem["tasks"]), "成本矩阵行数错误")
    for index, row in enumerate(matrix):
        require(isinstance(row, list) and len(row) == len(problem["resources"]),
                f"成本矩阵第 {index + 1} 行宽度错误")
        for column, value in enumerate(row):
            require(value is None or (type(value) is int and abs(value) < COST_LIMIT),
                    f"成本矩阵第 {index + 1} 行第 {column + 1} 列需要整数（最多 1000 位）或 null")


COST_LIMIT = 10**1000


def fingerprint(problem):
    encoded = json.dumps(problem, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("ascii")).hexdigest()


def load_json(path):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"JSON 包含重复字段 {key!r}")
            result[key] = value
        return result

    def invalid_constant(token):
        raise ValueError(f"JSON 不接受 {token}")

    if path == "-":
        raw = sys.stdin.buffer.read().decode("utf-8")
    else:
        with open(path, encoding="utf-8") as stream:
            raw = stream.read()
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def integer_vector(values, size, name):
    require(isinstance(values, list) and len(values) == size and
            all(type(value) is int for value in values), f"{name} 的长度或整数类型错误")


def verify(problem, proof):
    """Return only independently recomputed facts; raise ValueError on the first failed check."""
    validate_instance(problem)
    require(isinstance(proof, dict) and proof.get("format") == FORMAT, "证书格式错误")
    require(proof.get("instance_sha256") == fingerprint(problem), "证书与实例摘要不符")
    tasks, resources, costs = problem["tasks"], problem["resources"], problem["costs"]
    common = {"format", "instance_sha256", "status"}
    if proof.get("status") == "infeasible":
        fields(proof, common | {"tasks", "neighbors"}, "Hall 证书")
        selected, claimed = proof["tasks"], proof["neighbors"]
        labels(selected, "证书 tasks")
        labels(claimed, "证书 neighbors")
        chosen = set(selected)
        require(chosen.issubset(tasks), "Hall 集包含未知任务")
        neighbors = {resources[j] for i, task in enumerate(tasks) if task in chosen
                     for j, value in enumerate(costs[i]) if value is not None}
        require(neighbors == set(claimed), "Hall 邻域与原图不符")
        require(len(neighbors) < len(chosen), "Hall 邻域没有严格缺额")
        return {"verified": "infeasible", "task_count": len(chosen),
                "neighbor_count": len(neighbors), "deficit": len(chosen) - len(neighbors)}

    require(proof.get("status") == "optimal", "证书状态错误")
    fields(proof, common | {"assignment", "cost", "u", "v"}, "最优证书")
    assignment, u, v = proof["assignment"], proof["u"], proof["v"]
    labels(assignment, "assignment")
    require(len(assignment) == len(tasks), "任务覆盖不完整")
    integer_vector(u, len(tasks), "u")
    integer_vector(v, len(resources), "v")
    require(all(value <= 0 for value in v), "资源对偶势必须非正")
    by_name = {name: j for j, name in enumerate(resources)}
    summed = 0
    for i, name in enumerate(assignment):
        require(name in by_name, "匹配包含未知资源")
        j = by_name[name]
        value = costs[i][j]
        require(value is not None, f"任务 {tasks[i]} 匹配了禁用边")
        require(value == u[i] + v[j], f"任务 {tasks[i]} 的匹配边未取等")
        summed += value
        for k, edge in enumerate(costs[i]):
            require(edge is None or u[i] + v[k] <= edge,
                    f"对偶不可行于 {tasks[i]} / {resources[k]}")
    require(type(proof["cost"]) is int and summed == proof["cost"], "匹配成本与声明不符")
    bound = sum(u) + sum(v)
    require(summed == bound, "原目标与对偶下界不相等")
    return {"verified": "optimal", "primal_cost": summed, "dual_bound": bound}


def explain(problem, proof, result):
    """Render a checked certificate for the person making the assignment."""
    if result["verified"] == "infeasible":
        return "\n".join([
            f"无法覆盖全部任务。{result['task_count']} 项任务共用 {result['neighbor_count']} 个相容资源，缺额 {result['deficit']}。",
            "受限任务：" + "、".join(proof["tasks"]),
            "全部相容资源：" + ("、".join(proof["neighbors"]) or "无"),
        ])
    lines = [f"最优指派已复核。原目标 {result['primal_cost']}，对偶下界 {result['dual_bound']}。"]
    by_name = {name: j for j, name in enumerate(problem["resources"])}
    for i, (task, resource) in enumerate(zip(problem["tasks"], proof["assignment"])):
        j = by_name[resource]
        lines.append(f"{task} → {resource}  成本 {problem['costs'][i][j]}"
                     f"  （行势 {proof['u'][i]}，列势 {proof['v'][j]}）")
    used = set(proof["assignment"])
    spare = [name for name in problem["resources"] if name not in used]
    lines.append("闲置资源：" + ("、".join(spare) or "无"))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="独立复核指派证书")
    parser.add_argument("instance", help="实例文件或 -（标准输入）")
    parser.add_argument("certificate", help="证书文件或 -（标准输入）")
    parser.add_argument("--explain", action="store_true", help="输出中文明细")
    args = parser.parse_args()
    try:
        require((args.instance, args.certificate) != ("-", "-"), "仅一个文件可使用标准输入")
        problem, proof = load_json(args.instance), load_json(args.certificate)
        result = verify(problem, proof)
        print(explain(problem, proof, result) if args.explain else json.dumps(result, ensure_ascii=False))
    except (ValueError, OSError, RecursionError) as error:
        print(f"复核失败：{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
