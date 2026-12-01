"""Synchronous semi-naive bottom-up evaluation and compact finite witnesses."""
import argparse
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from language import Parser, ProgramError, cli_atom, literal, show_atom, show_fact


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


def join(body, pivot, delta, known):
    # Each iterator is a depth-first cursor. No Python recursion or full join buffer.
    def choices(pos, binding):
        atom = body[pos]
        table = delta if pos == pivot else known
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
    delta = set(proofs)
    history = [len(delta)]
    while delta:
        known_table, delta_table = Relations(proofs), Relations(delta)
        new = {}
        for number, rule in enumerate(program.rules, 1):
            for pivot, atom in enumerate(rule.body):
                if not delta_table.rows.get(atom.name):
                    continue
                for binding, parents in join(rule.body, pivot, delta_table, known_table):
                    target = rule.head.ground(binding)
                    if target not in proofs and target not in new:
                        new[target] = Reason(len(history), rule.line, number, parents)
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


def run(program, queries, explain_goal):
    proofs, rounds = evaluate(program)
    table = Relations(proofs)
    answers = []
    for q in queries:
        bindings = [unify(q, row, {}) for row in table.lookup(q, {})]
        answers.append({"query": show_atom(q), "variables": q.variables(),
                        "bindings": [b for b in bindings if b is not None]})
    return {"rounds": rounds, "facts": len(proofs), "answers": answers,
            "goal": show_fact(explain_goal) if explain_goal else None,
            "proof": explain(explain_goal, proofs) if explain_goal else []}


def render(result):
    print("每轮新增（第 0 轮为输入）", " → ".join(map(str, result["rounds"])))
    print("闭包事实数", result["facts"])
    for ans in result["answers"]:
        print(f"?- {ans['query']}.   [{len(ans['bindings'])}]")
        for binding in ans["bindings"]:
            print("  ", ", ".join(f"{k} = {literal(v)}" for k, v in binding.items()) or "true")
    if result["goal"]:
        print("推导", result["goal"])
        if not result["proof"]:
            print("   未导出")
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
    parser.add_argument("--json", action="store_true", help="输出可机器读取的 JSON")
    args = parser.parse_args()
    try:
        source = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        program = Parser(source).program()
        queries = program.queries + [cli_atom(q, program) for q in args.query]
        goal = cli_atom(args.explain, program) if args.explain is not None else None
        if goal and goal.variables():
            raise ProgramError("--explain requires a ground atom")
        result = run(program, queries, goal.ground({}) if goal else None)
    except (OSError, UnicodeError, ProgramError) as error:
        parser.exit(2, f"kiln: {error}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        render(result)


if __name__ == "__main__":
    main()
