"""Proof checker with separate containment and proper suffix/prefix enumeration.

Imports only the input contract. No enumeration or reduction code is shared
with the producer.
"""
import json

from spec import require, specification


def same(actual, expected, context):
    # Python compares True == 1. Proof fields use strict JSON types.
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), context)


def positions(host, sub):
    for pos in range(len(host) - len(sub) + 1):
        if host.startswith(sub, pos):
            yield pos


def critical_words(rules):
    for i, (a, _) in enumerate(rules):
        for j in range(i, len(rules)):
            b = rules[j][0]
            # Positive displacement means b begins to the right of a.
            hosts = {k: a for k in positions(a, b)}
            hosts.update({-k: b for k in positions(b, a)})
            for length in range(1, min(len(a), len(b))):
                if a[-length:] == b[:length]:
                    hosts[len(a) - length] = a + b[length:]
                if b[-length:] == a[:length]:
                    hosts[length - len(b)] = b + a[length:]
            for displacement, host in sorted(hosts.items()):
                if i != j or displacement > 0:
                    yield {"word": host, "arms": [[i+1, max(0, -displacement)],
                                                  [j+1, max(0, displacement)]]}


def preferred(w, rules):
    for pos in range(len(w)):
        for number, (lhs, _) in enumerate(rules, 1):
            if w.startswith(lhs, pos):
                return [number, pos]
    return None


def replay(w, arm, rules):
    number, pos = arm
    lhs, rhs = rules[number-1]
    require(0 <= pos and w[pos:pos+len(lhs)] == lhs, "替换位置与左侧不符")
    return w[:pos] + rhs + w[pos+len(lhs):]


def check_trace(w, trace, rules, allowance):
    require(type(trace) is list and len(trace) <= allowance, "路径超出归约预算")
    for step in trace:
        candidate = preferred(w, rules)
        require(candidate is not None, "路径从不可约词继续")
        same(step, candidate, "路径中的规则或位置错误")
        w = replay(w, candidate, rules)
    done = preferred(w, rules) is None
    require(done or len(trace) == allowance, "归约在预算用尽前中断")
    return w, done


UNBOUND = object()


def verify(report, against=UNBOUND):
    require(isinstance(report, dict) and report.get("format") == "overlap-forge/1", "报告格式错误")
    require(set(report) == {"format", "input", "status", "reason", "rules", "rounds", "used", "queries"},
            "报告字段不完整或含未知字段")
    inp = specification(report.get("input"))
    if against is not UNBOUND:
        try:
            bound = specification(against)
        except ValueError as err:
            raise ValueError(f"外部输入绑定失败：{err}") from err
        same(inp, bound, "外部输入绑定失败：报告与指定原始输入不符")
    limits = inp["limits"]

    def larger_first(a, b):
        def rank(w):
            return len(w), [inp["alphabet"].index(c) for c in w]
        return (b, a) if rank(a) < rank(b) else (a, b)

    rules, entries = [], []
    for number, (a, b) in enumerate(inp["equations"], 1):
        lhs, rhs = larger_first(a, b)
        if lhs != rhs and (lhs, rhs) not in rules:
            rules.append((lhs, rhs))
            entries.append(dict(lhs=lhs, rhs=rhs, equation=number))

    rounds = report.get("rounds")
    require(type(rounds) is list and 1 <= len(rounds) <= limits["new_rules"]+1, "轮数错误")
    peaks = steps = additions = 0
    for n, record in enumerate(rounds, 1):
        require(isinstance(record, dict), "轮记录须为对象")
        stop = record.get("stop")
        visits = record.get("visits")
        require(type(visits) is list, "缺少检查记录")
        require(set(record) == ({"visits", "stop", "pending"} if stop == "peaks" else {"visits", "stop"}),
                "轮字段不符")
        expected = critical_words(rules)
        decision = None
        for visit in visits:
            require(decision is None, "分歧或预算中断后仍有峰记录")
            peak = next(expected, None)
            require(peak is not None and peaks < limits["peaks"], "峰数量超出枚举或预算")
            require(isinstance(visit, dict) and set(visit) == {"word", "arms", "traces", "ends"}, "峰字段错误")
            same([visit["word"], visit["arms"]], [peak["word"], peak["arms"]], "临界词、位置或规则编号错误")
            traces = visit["traces"]
            require(type(traces) is list and len(traces) == 2, "分支路径须有两条")
            ends = [replay(peak["word"], arm, rules) for arm in peak["arms"]]
            peaks += 1
            for k in range(2):
                if decision == "steps":
                    same(traces[k], [], "预算耗尽后仍有替换")
                    continue
                ends[k], done = check_trace(ends[k], traces[k], rules, limits["steps"] - steps)
                steps += len(traces[k])
                if not done:
                    decision = "steps"
            same(visit["ends"], ends, "分支终点错误")
            if decision is None and ends[0] != ends[1]:
                pair = larger_first(*ends)
                if additions == limits["new_rules"]:
                    decision = "new_rules"
                elif len(pair[0]) > limits["rule_length"]:
                    decision = "rule_length"
                else:
                    decision = "add"
                    rules.append(pair)
                    entries.append(dict(lhs=pair[0], rhs=pair[1], round=n))
                    additions += 1

        if decision is None:
            unvisited = next(expected, None)
            if unvisited is None:
                decision = "closed"
            else:
                require(peaks == limits["peaks"], "漏检临界峰")
                same(record.get("pending"), unvisited, "未处理峰错误")
                decision = "peaks"
        same(stop, decision, "轮停止原因错误")
        require((n < len(rounds)) == (stop == "add"), "新增规则后须重开完整检查")
    same(report.get("rules"), entries, "规则或来由错误")
    status = "closed" if stop == "closed" else "budget"
    same([report.get("status"), report.get("reason")], [status, stop], "全局结论错误")
    same(report.get("used"), dict(new_rules=additions, peaks=peaks, steps=steps), "资源计数错误")
    queries = report.get("queries")
    require(type(queries) is list and len(queries) == len(inp["words"]), "查询数量错误")
    for w, q in zip(inp["words"], queries):
        require(isinstance(q, dict), "查询报告须为对象")
        end, done = check_trace(w, q.get("trace"), rules, limits["query_steps"])
        label = "paused" if not done else ("canonical" if status == "closed" else "irreducible")
        same(q, dict(word=w, end=end, trace=q["trace"], status=label), "查询结果错误")
    return {"verified": True, "status": status, "reason": stop, "rounds": len(rounds),
            "final_closed_peaks": len(visits) if status == "closed" else None}
