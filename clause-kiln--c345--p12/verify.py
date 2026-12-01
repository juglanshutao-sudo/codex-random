"""Offline regression suite and independent ground-model oracle. Run from project root."""
import itertools
import json
import random
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from kiln import evaluate, explain
from language import Parser, ProgramError


def ground_model(program):
    """Enumerate all ground rule instances, then apply all satisfied instances in parallel."""
    constants = {v for _, row in program.facts for v in row}
    instances = {}
    for rule in program.rules:
        for atom in (rule.head, *rule.body):
            constants.update(t.value for t in atom.terms if not t.variable)
    for n, rule in enumerate(program.rules, 1):
        names = sorted({t.value for atom in rule.body for t in atom.terms if t.variable})
        for values in itertools.product(sorted(constants), repeat=len(names)):
            env = dict(zip(names, values))
            def subst(atom):
                return atom.name, tuple(env[t.value] if t.variable else t.value for t in atom.terms)
            instances[(n, tuple(subst(a) for a in rule.body))] = subst(rule.head)
    first = dict.fromkeys(program.facts, 0)
    tick = 1
    while True:
        new = {head for (_, parents), head in instances.items()
               if head not in first and all(p in first for p in parents)}
        if not new:
            return first, instances
        first.update(dict.fromkeys(new, tick))
        tick += 1


def check(source):
    p = Parser(source).program()
    first, instances = ground_model(p)
    proofs, rounds = evaluate(p)
    assert first == {k: v.tick for k, v in proofs.items()}
    assert sum(rounds) == len(proofs) and rounds[-1] == 0
    for fact, r in proofs.items():
        if r.rule:
            assert instances[r.rule, r.parents] == fact
            assert r.line == p.rules[r.rule - 1].line
            assert r.tick == 1 + max(first[parent] for parent in r.parents)
        else:
            assert not r.parents and first[fact] == 0 and r.line == p.facts[fact]
    return p, proofs, rounds


def invoke(*args, source=None):
    return subprocess.run([sys.executable, "-B", "kiln.py", *args], input=source,
                          capture_output=True, text=True)


def main():
    v0 = subprocess.check_output([sys.executable, "evidence/v0.py"], text=True)
    assert v0 == Path("evidence/v0.txt").read_text()
    print("V0 matches saved output")
    goal = 'arrives("样品 A", kiln)'
    process = invoke("examples/route.dl", "--explain", goal)
    assert process.returncode == 0 and process.stdout == Path("evidence/route.txt").read_text()
    route = json.loads(invoke("examples/route.dl", "--json", "--explain", goal).stdout)
    assert [len(ans["bindings"]) for ans in route["answers"]] == [4, 2, 0]
    assert len(route["proof"]) == 8
    print("Route =", route["rounds"], "proof =", len(route["proof"]))
    for f in sorted(Path("examples").glob("*.dl")):
        _, proofs, rounds = check(f.read_text())
        print(f, len(proofs), rounds)
    assert json.loads(invoke("examples/pairing.dl", "--json").stdout)["answers"][1]["bindings"] == [{}]

    fixtures = [
        "", 'signal(). ok() :- signal().',
        'p(X) :- q(X). q(X) :- p(X).',
        'p(a). p(a). p(X) :- p(X).',
        'p(a,b). p(b,b). same(X) :- p(X,X).',
        's(a). t(b). u(X,Y) :- s(X),t(Y).',
        'p(a). g("X",Z) :- p(Z).',
        'p("a,#. b"). p("😀"). p(""). q(X) :- p(X).',
        'p(a). q(b). r(c). mix(B,A) :- p(A),q(B),r(C).',
        'r(a,a). s(a). s(b). t(Z,X,Y) :- r(X,X),s(Z),s(Y),s(Y).',
        'p(a). p(b). p(c). q(X) :- p(X). q(X) :- p(X). r(X) :- q(X),q(X).'
    ]
    for source in fixtures:
        check(source)

    # Vary rule templates as well as data so the oracle can detect missed delta positions.
    rng = random.Random(741)
    rules = ["p(X,Y) :- p(X,Z),p(Z,Y).", "p(X,Y) :- q(X,Z),p(Z,Y).",
             "q(X,Y) :- p(Y,X).", "q(X,b) :- p(X,X).", "r(X) :- q(a,X).",
             "q(X,X) :- r(X).", "p(X,Y) :- r(X),r(Y).", "ok() :- r(X),q(X,Y)."]
    counts = []
    for index in range(80):
        edb = [f"{name}({x},{y})." for name in "pq" for x in "abc" for y in "abc"
               if rng.random() < .16]
        _, proofs, rounds = check("\n".join(edb + rng.sample(rules, rng.randrange(1, 9))))
        counts.append([index, len(edb), len(proofs), rounds])
    print("Independent grounded models:", len(fixtures) + len(counts), "fixtures + seeded programs")
    if "--cases" in sys.argv:
        print(json.dumps(counts, separators=(",", ":")))
    else:
        assert json.loads(Path("evidence/seeded.json").read_text()) == counts
    # External second engine: all 16 directed graphs (including self loops) on two nodes.
    with sqlite3.connect(":memory:") as db:
        db.execute("create table edge(x,y)")
        for mask in range(16):
            db.execute("delete from edge")
            edges = [e for i, e in enumerate(itertools.product("ab", repeat=2)) if mask >> i & 1]
            db.executemany("insert into edge values (?,?)", edges)
            expected = set(db.execute("""with recursive path(x,y) as (select * from edge
                union select path.x,edge.y from path join edge on path.y=edge.x)
                select * from path"""))
            _, proofs, _ = check(" ".join(f"e({x},{y})." for x,y in edges) +
                                 " p(X,Y) :- e(X,Y). p(X,Z) :- p(X,Y),e(Y,Z).")
            assert expected == {row for name, row in proofs if name == "p"}
    print("SQLite recursive CTE:", 16, "graphs")

    bad = ["r(X).", "r(Y) :- e(X).", "e(a). e(a,b).", "p(a)", "p(A a).",
           "a(b) :- .", "# comment\np(a). !", 'p("\\q").', 'p("\\ud800").', "p(x(y))."]
    for source in bad:
        try:
            Parser(source).program()
        except ProgramError:
            continue
        raise AssertionError(source)
    for flag, arg in [("--explain","p(X)"), ("--query","missing(a)"), ("--query","p()"),
                      ("--query","p(a)."), ("--query","")]:
        proc = invoke("-", flag, arg, source="p(a).")
        assert proc.returncode == 2 and "Traceback" not in proc.stderr
    proc = invoke("-", "--explain", "p(b)", "--query", "p(X)", "--json", source="p(a).")
    output = json.loads(proc.stdout)
    assert output["proof"] == [] and output["answers"][0]["bindings"] == [{"X":"a"}]
    print("Invalid inputs:", len(bad) + 5, "rejected. Stdin, query and absent proof OK.")
    print("PASS")


if __name__ == "__main__":
    main()
