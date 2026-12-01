"""Critical peaks of finite, strictly length-decreasing literal string rules."""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    name: str
    lhs: str
    rhs: str

    def step(self, word, at):
        return {"rule": self.name, "at": at,
                "to": word[:at] + self.rhs + word[at + len(self.lhs):]}


def read_rules(data):
    if not isinstance(data, dict) or set(data) != {"rules"} or not isinstance(data["rules"], list):
        raise ValueError('顶层对象须只含 rules 数组')
    result, names = [], set()
    for index, row in enumerate(data["rules"], 1):
        if not isinstance(row, dict) or set(row) != {"id", "lhs", "rhs"}:
            raise ValueError(f"规则 {index} 须含 id、lhs、rhs 三个字段")
        if not all(isinstance(s, str) for s in row.values()):
            raise ValueError(f"规则 {index} 各字段均须为字符串")
        for value in row.values():
            value.encode("utf-8", errors="strict")
        name, lhs, rhs = row["id"], row["lhs"], row["rhs"]
        if not name or name in names:
            raise ValueError(f"规则 {index} 的 id 须非空且唯一")
        if len(lhs) <= len(rhs):
            raise ValueError(f"规则 {name!r} 必须严格缩短 Unicode 码点长度")
        result.append(Rule(name, lhs, rhs))
        names.add(name)
    return result


def steps(word, rules):
    for rule in rules:
        at = word.find(rule.lhs)
        while at >= 0:
            yield rule.step(word, at)
            at = word.find(rule.lhs, at + 1)


def peaks(rules):
    for i, left in enumerate(rules):
        for j in range(i, len(rules)):
            right = rules[j]
            a, b = left.lhs, right.lhs
            for shift in range(1 - len(b), len(a)):
                # The same rule at the same site is one move. Reflection of its
                # two sites by exchanging branch names is already enumerated.
                if i == j and shift <= 0:
                    continue
                start, stop = max(0, shift), min(len(a), shift + len(b))
                if a[start:stop] != b[start - shift:stop - shift]:
                    continue
                x, y = max(0, -shift), max(0, shift)
                source = b[:x] + a + b[len(a) - shift:]
                overlap = stop - start
                if x == y and len(a) == len(b):
                    kind = "coincident"
                elif overlap == min(len(a), len(b)):
                    kind = "inclusion"
                else:
                    kind = "overlap"
                yield source, kind, left.step(source, x), right.step(source, y)


class Search:
    """Breadth-first tree, retaining at most limit distinct words including root."""
    def __init__(self, root, rules, limit):
        self.parent = {root: None}
        self.leaves = set()
        self.complete = True
        queue = deque([root])
        while queue:
            word = queue.popleft()
            reducible = False
            for move in steps(word, rules):
                reducible = True
                child = move["to"]
                if child in self.parent:
                    continue
                if len(self.parent) == limit:
                    self.complete = False
                    continue
                self.parent[child] = (word, move)
                queue.append(child)
            if not reducible:
                self.leaves.add(word)

    def path(self, end):
        path = []
        while self.parent[end] is not None:
            end, move = self.parent[end]
            path.append(move)
        return path[::-1]


def shortlex(word):
    return len(word), word


def judge(source, kind, first, second, rules, limit):
    paths = [[first], [second]]
    result = {"source": source, "kind": kind, "paths": paths}
    if first["to"] == second["to"]:
        result.update(status="joined", common=first["to"])
        return result
    left = Search(first["to"], rules, limit)
    right = Search(second["to"], rules, limit)
    common = left.parent.keys() & right.parent.keys()
    result["seen"] = [len(left.parent), len(right.parent)]
    result["complete"] = [left.complete, right.complete]
    if common:
        end = min(common, key=shortlex)
        paths[0].extend(left.path(end))
        paths[1].extend(right.path(end))
        result.update(status="joined", common=end)
    elif left.complete and right.complete:
        ends = [min(side.leaves, key=shortlex) for side in (left, right)]
        paths[0].extend(left.path(ends[0]))
        paths[1].extend(right.path(ends[1]))
        result.update(status="separated", normal_forms=ends)
    else:
        result["status"] = "unknown"
    return result


def check(rules, limit):
    results = [judge(*p, rules, limit) for p in peaks(rules)]
    statuses = {p["status"] for p in results}
    if "separated" in statuses:
        status = "nonconfluent"
    elif "unknown" in statuses:
        status = "unknown"
    else:
        status = "confluent"
    return {"mode": "check", "status": status, "limit": limit, "peaks": results}


def word_report(word, rules, limit):
    word.encode("utf-8", errors="strict")
    search = Search(word, rules, limit)
    forms = sorted(search.leaves, key=shortlex)
    if len(forms) >= 2:
        status = "multiple"
    elif search.complete:
        status = "unique"
    else:
        status = "unknown"
    return {"mode": "word", "word": word, "status": status, "limit": limit,
            "seen": len(search.parent), "complete": search.complete,
            "forms": [{"word": x, "path": search.path(x)} for x in forms]}
