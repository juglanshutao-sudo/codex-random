"""Synchronous semi-naive bottom-up evaluation and compact finite witnesses."""
import argparse
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from language import Atom, Parser, ProgramError, Term, cli_atom, literal, show_atom, show_fact


class Relations:
    """Build ordered projections on demand for the current immutable snapshot."""
    def __init__(self, facts):
        self.rows = defaultdict(list)
        for name, values in sorted(facts):
            self.rows[name].append(values)
        self.indexes = {}

    def lookup(self, atom, binding):
        columns = tuple(i for i, t in enumerate(atom.terms)
                        if not t.variable or t.value in binding)
        if not columns:
            return self.rows[atom.name]
        key = atom.name, columns
        if key not in self.indexes:
            index = defaultdict(list)
            for row in self.rows[atom.name]:
                index[tuple(row[i] for i in columns)].append(row)
            self.indexes[key] = index
        bound_terms = (atom.terms[i] for i in columns)
        values = tuple(binding[t.value] if t.variable else t.value for t in bound_terms)
        return self.indexes[key].get(values, ())


def unify(atom, row, binding):
    result = binding.copy()
    for t, value in zip(atom.terms, row):
        expected = result.setdefault(t.value, value) if t.variable else t.value
        if expected != value:
            return None
    return result


def join(body, pivot, old, delta, known):
    # Each iterator is a depth-first cursor. No Python recursion or full join buffer.
    def choices(pos, binding):
        atom = body[pos]
        if pos < pivot:
            table = old
        elif pos == pivot:
            table = delta
        else:
            table = known
        for row in table.lookup(atom, binding):
            extended = unify(atom, row, binding)
            if extended is not None:
                yield extended, (atom.name, row)

    cursors = [choices(0, {})]
    parents = []
    while cursors:
        result = next(cursors[-1], None)
        if result is None:
            cursors.pop()
            if parents:
                parents.pop()
            continue
        binding, fact = result
        if len(cursors) == len(body):
            yield binding, (*parents, fact)
        else:
            parents.append(fact)
            cursors.append(choices(len(cursors), binding))


@dataclass(frozen=True)
class Reason:
    tick: int
    line: int
    rule: int
    parents: tuple


def evaluate(program):
    proofs = {fact: Reason(0, line, 0, ()) for fact, line in program.facts.items()}
    fixed_heads = [None if rule.head.variables() else rule.head.ground({})
                   for rule in program.rules]
    delta = set(proofs)
    history = [len(delta)]
    while delta:
        known_table, delta_table = Relations(proofs), Relations(delta)
        old_table = Relations(proofs.keys() - delta)
        new = {}
        for number, (rule, fixed) in enumerate(zip(program.rules, fixed_heads), 1):
            for pivot, atom in enumerate(rule.body):
                # All variable assignments for this rule imply the same fixed head.
                if fixed is not None and (fixed in proofs or fixed in new):
                    break
                if not delta_table.rows.get(atom.name):
                    continue
                for binding, parents in join(rule.body, pivot, old_table, delta_table, known_table):
                    target = rule.head.ground(binding)
                    if target not in proofs and target not in new:
                        new[target] = Reason(len(history), rule.line, number, parents)
                    if fixed is not None:
                        break
        proofs.update(new)
        delta = set(new)
        history.append(len(delta))
    return proofs, history


def explain(target, proofs):
    if target not in proofs:
        return []
    seen, agenda, records = set(), [target], []
    while agenda:
        fact = agenda.pop()
        if fact in seen:
            continue
        seen.add(fact)
        reason = proofs[fact]
        records.append({"fact": show_fact(fact), "round": reason.tick,
                        "line": reason.line, "rule": reason.rule,
                        "parents": [show_fact(x) for x in reason.parents]})
        agenda.extend(reversed(reason.parents))
    return records


def inspect_rule(rule, head_binding, table, limit):
    """Find the shortest impossible body prefix under the requested head binding."""
    last_use = {var: i for i, atom in enumerate(rule.body) for var in atom.variables()}
    states = [tuple(head_binding.items())]
    steps = 0
    for i, atom in enumerate(rule.body):
        next_states = {}
        detail = {"position": i + 1, "atom": show_atom(atom), "input_states": len(states)}
        for state in states:
            binding = dict(state)
            if steps == limit:
                return dict(detail, status="limit", steps=steps)
            steps += 1  # One bound relation lookup.
            for row in table.lookup(atom, binding):
                if steps == limit:
                    return dict(detail, status="limit", steps=steps)
                steps += 1  # One candidate row inspected (even if repeated variables disagree).
                extended = unify(atom, row, binding)
                if extended is not None:
                    # Bindings that agree on every variable used later have identical
                    # possible continuations. An insertion-ordered set keeps one copy.
                    key = tuple(sorted((v, x) for v, x in extended.items() if last_use[v] > i))
                    next_states[key] = None
        if not next_states:
            sample = dict(next(iter(states)))
            terms = tuple(Term(sample[t.value], False) if t.variable and t.value in sample else t
                          for t in atom.terms)
            return dict(detail, status="blocked", steps=steps, sample=show_atom(Atom(atom.name, terms)))
        states = next_states
    raise AssertionError("A matching rule body must have produced the requested head")


def diagnose_missing(target, program, table, limit):
    reports = []
    for n, rule in enumerate(program.rules, 1):
        if rule.head.name != target[0]:
            continue
        report = {"rule": n, "line": rule.line, "head": show_atom(rule.head)}
        binding = unify(rule.head, target[1], {})
        if binding is None:
            report["status"] = "head_conflict"
        else:
            report.update(inspect_rule(rule, binding, table, limit))
        reports.append(report)
    return {"step_limit_per_rule": limit, "rules": reports}


def run(program, queries, explain_goal, diagnostic_limit=2000):
    proofs, rounds = evaluate(program)
    table = Relations(proofs)
    answers = []
    for q in queries:
        bindings = [unify(q, row, {}) for row in table.lookup(q, {})]
        answers.append({"query": show_atom(q), "variables": q.variables(),
                        "bindings": [b for b in bindings if b is not None]})
    output = {"rounds": rounds, "facts": len(proofs), "answers": answers,
              "goal": show_fact(explain_goal) if explain_goal else None,
              "proof": explain(explain_goal, proofs) if explain_goal else []}
    if explain_goal is not None and explain_goal not in proofs:
        output["missing"] = diagnose_missing(explain_goal, program, table, diagnostic_limit)
    return output


def render(result):
    print("每轮新增（第 0 轮为输入）", " → ".join(map(str, result["rounds"])))
    print("闭包事实数", result["facts"])
    for ans in result["answers"]:
        print(f"?- {ans['query']}.   [{len(ans['bindings'])}]")
        for binding in ans["bindings"]:
            print("  ", ", ".join(f"{k} = {literal(v)}" for k, v in binding.items()) or "true")
    if result["goal"]:
        print("推导", result["goal"])
        if "missing" in result:
            rules = result["missing"]["rules"]
            print("   未导出。输入事实中找不到该目标。")
            if not rules:
                print("   没有以该谓词为结论的规则。")
            for report in rules:
                label = f"   R{report['rule']} L{report['line']}"
                if report["status"] == "head_conflict":
                    print(label, f"规则头 {report['head']} 与目标不匹配。")
                elif report["status"] == "limit":
                    print(label, f"已用完 {report['steps']} 步，前提 {report['position']} 尚未查完。")
                else:
                    print(label, f"前提 {report['position']} {report['atom']} 无匹配。",
                          f"检查了全部 {report['input_states']} 组前缀状态，例如 {report['sample']}。")
        for record in result["proof"]:
            rule = record["rule"]
            how = f"R{rule}" if rule else "输入"
            parents = " ∧ ".join(record["parents"])
            print(f"  [{record['round']}] {record['fact']}  ← {how} L{record['line']} {parents}".rstrip())


def main():
    parser = argparse.ArgumentParser(description="推导窑 · 查询有限正 Datalog 程序")
    parser.add_argument("file", help="UTF-8 .dl 文件，- 表示标准输入")
    parser.add_argument("--query", action="append", default=[], metavar="ATOM", help="追加查询，可重复")
    parser.add_argument("--explain", metavar="GROUND_ATOM", help="追查一个具体事实")
    parser.add_argument("--diagnostic-limit", metavar="N", type=int, default=2000,
                        help="未导出时每条候选规则的诊断步数上限（默认 2000）")
    parser.add_argument("--json", action="store_true", help="输出可机器读取的 JSON")
    args = parser.parse_args()
    if args.diagnostic_limit < 1:
        parser.error("--diagnostic-limit must be positive")
    try:
        source = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        program = Parser(source).program()
        queries = program.queries + [cli_atom(q, program) for q in args.query]
        goal = cli_atom(args.explain, program) if args.explain is not None else None
        if goal and goal.variables():
            raise ProgramError("--explain requires a ground atom")
        result = run(program, queries, goal.ground({}) if goal else None, args.diagnostic_limit)
    except (OSError, UnicodeError, ProgramError) as error:
        parser.exit(2, f"kiln: {error}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        render(result)


if __name__ == "__main__":
    main()
