"""Primal-dual minimum-cost injection, with a Hall witness on a failed augmentation."""
import argparse
import json
import sys

from verify import FORMAT, fingerprint, load_json, validate_instance


def solve(problem):
    validate_instance(problem)
    tasks, resources, costs = problem["tasks"], problem["resources"], problem["costs"]
    proof = {"format": FORMAT, "instance_sha256": fingerprint(problem)}
    # Row minima give feasible potentials even when every incident cost is negative.
    u = [min((cost for cost in row if cost is not None), default=0) for row in costs]
    v = [0] * len(resources)
    assigned = [None] * len(tasks)
    owner = [None] * len(resources)
    for root in range(len(tasks)):
        tree_rows = []
        tree_cols = []
        visited = [False] * len(resources)
        slack = [None] * len(resources)
        parent = [None] * len(resources)
        row = root
        while True:
            tree_rows.append(row)
            for col, cost in enumerate(costs[row]):
                if visited[col] or cost is None:
                    continue
                gap = cost - u[row] - v[col]
                if slack[col] is None or gap < slack[col]:
                    slack[col], parent[col] = gap, row
            # Consider the whole tree's frontier, including edges from earlier rows.
            col = min((j for j, gap in enumerate(slack) if gap is not None and not visited[j]),
                      key=slack.__getitem__, default=None)
            if col is None:
                return {**proof, "status": "infeasible",
                        "tasks": [tasks[i] for i in sorted(tree_rows)],
                        "neighbors": [resources[j] for j in sorted(tree_cols)]}
            step = slack[col]
            for i in tree_rows:
                u[i] += step
            for j in tree_cols:
                v[j] -= step
            for j, gap in enumerate(slack):
                if gap is not None and not visited[j]:
                    slack[j] -= step
            if owner[col] is None:
                while col is not None:
                    row = parent[col]
                    previous = assigned[row]
                    assigned[row], owner[col] = col, row
                    col = previous
                break
            visited[col] = True
            tree_cols.append(col)
            row = owner[col]
    return {**proof, "status": "optimal", "assignment": [resources[j] for j in assigned],
            "cost": sum(costs[i][j] for i, j in enumerate(assigned)), "u": u, "v": v}


def main():
    parser = argparse.ArgumentParser(description="求解覆盖所有任务的最低成本指派并输出证书")
    parser.add_argument("instance", help="实例文件或 -（标准输入）")
    args = parser.parse_args()
    try:
        print(json.dumps(solve(load_json(args.instance)), indent=2, ensure_ascii=False))
    except (ValueError, OSError, RecursionError) as error:
        print(f"求解失败：{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
