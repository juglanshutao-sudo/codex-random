"""Ordered SLD with a stack of untried, head-unifiable alternatives."""
from dataclasses import dataclass
from horn import Goal, display
from terms import TermLimit, fresh_term, match, render_term

def fresh(goal, scope):
    args = tuple(fresh_term(term, scope) for term in goal.args)
    return Goal(goal.name, args, goal.line, goal.column)

@dataclass(frozen=True)
class Frame:
    number: int
    boundary: int

@dataclass(frozen=True)
class Pending:
    goal: Goal
    owner: Frame
    tail: object

def prepend(goals, owner, tail):
    for goal in reversed(goals):
        tail = Pending(goal, owner, tail)
    return tail

@dataclass(frozen=True)
class Proof:
    label: str
    previous: 'Proof | None'

def proof_path(proof):
    labels = []
    while proof is not None:
        labels.append(proof.label)
        proof = proof.previous
    return list(reversed(labels))

@dataclass
class Candidate:
    label: str
    todo: Pending | None
    env: dict
    proof: Proof | None

def reify(variables, env):
    aliases = {}
    def alias(var):
        return aliases.setdefault(var, f"_G{len(aliases)+1}")
    return {name: render_term(var, env, alias) for name, var in variables.items()}

def verify_program(db, goals):
    for body in [goals] + [c.body for group in db.values() for c in group]:
        for g in body:
            if g.name != "!" and g.key not in db:
                raise ValueError(f"第 {g.line} 行第 {g.column} 列的谓词 {g.name}/{len(g.args)} 未定义")

def walk(db, goals, variables, limit=2000, proofs=False):
    step = answers = 0
    try:
        for event in search(db, goals, variables, limit, proofs):
            step = event.get("step", step)
            if event["kind"] == "answer":
                answers += 1
            yield event
    except TermLimit as exc:
        yield dict(kind="end", status="truncated", reason=str(exc), steps=step+1, answers=answers)

def search(db, goals, variables, limit, proofs):
    if limit < 1:
        raise ValueError("步数上限必须为正整数")
    verify_program(db, goals)
    todo = prepend(goals, Frame(0, 0), None)
    env, stack = {}, []
    proof = None
    first_answer = {}
    calls = steps = answers = 0
    backtracking = False
    while True:
        if backtracking and not stack:
            yield dict(kind="end", status="exhausted", steps=steps, answers=answers)
            return
        if steps == limit:
            yield dict(kind="end", status="truncated", steps=steps, answers=answers)
            return
        steps += 1
        if backtracking:
            candidate = stack.pop()
            todo, env, proof = candidate.todo, candidate.env, candidate.proof
            yield dict(kind="redo", step=steps, candidate=candidate.label)
            backtracking = False
            continue
        if todo is None:
            answers += 1
            binding = reify(variables, env)
            answer = dict(kind="answer", step=steps, index=answers, binding=binding)
            if proofs:
                first = first_answer.setdefault(tuple(binding.items()), answers)
                answer.update(proof=proof_path(proof), same_binding_as=first if first != answers else None)
            yield answer
            backtracking = True
            continue
        goal, owner, tail = todo.goal, todo.owner, todo.tail
        if goal.name == "!":
            removed = [c.label for c in reversed(stack[owner.boundary:])]
            del stack[owner.boundary:]
            yield dict(kind="cut", step=steps, owner=owner.number, boundary=owner.boundary,
                       line=goal.line, column=goal.column, removed=removed,
                       kept=[c.label for c in reversed(stack)])
            todo = tail
            continue
        calls += 1
        frame = Frame(calls, len(stack))
        goal_label = display(goal, lambda arg: render_term(arg, env))
        candidates = []
        cycles = []
        for clause in db[goal.key]:
            head = fresh(clause.head, calls)
            matched, cycle = match(goal.args, head.args, env)
            if cycle is not None:
                cycles.append(dict(clause=clause.number, line=head.line, column=head.column,
                                   variable=cycle.name, scope=cycle.scope))
            if matched is not None:
                body = [fresh(g, calls) for g in clause.body]
                label = f"C{calls}/K{clause.number} {display(clause.head)}@{head.line}:{head.column}"
                branch_proof = Proof(label, proof) if proofs else None
                candidates.append(Candidate(label, prepend(body, frame, tail), matched, branch_proof))
        event = dict(kind="call", step=steps, call=calls, parent=owner.number,
                   goal=goal_label, boundary=frame.boundary,
                   selected=candidates[0].label if candidates else None,
                   pending=[c.label for c in candidates[1:]])
        if cycles:
            event["occurs_check"] = cycles
        yield event
        if candidates:
            first, *others = candidates
            stack.extend(reversed(others))
            todo, env, proof = first.todo, first.env, first.proof
        else:
            backtracking = True
