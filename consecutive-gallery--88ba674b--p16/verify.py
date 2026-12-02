"""Differential validation, with a factorial oracle confined to small walls."""
from collections import deque
from itertools import combinations, permutations
import json
import shlex
from math import factorial
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory

from gallery import Card, Gallery, SAMPLE, certificate, load, solve
from pq import Impossible, initial, reduce_tree
from probe import frontiers, interval

HERE = Path(__file__).resolve().parent
RNG = Random(1602)


def binary_rows(ids):
    return [frozenset(c) for size in range(len(ids)+1) for c in combinations(ids, size)]


def check_language(tree, legal, card):
    expected = frozenset(order for order in legal if interval(order, card))
    try:
        out = reduce_tree(tree, card)
        actual = frontiers(out)
        assert out.count() == len(actual)
        assert tuple(out.frontier()) in actual
    except Impossible:
        out, actual = None, frozenset()
    assert actual == expected, (card, tree.record(), actual ^ expected)
    return out, expected


def complete_states(ids):
    # BFS keys are languages of concrete permutations, independent of tree shape.
    all_orders = frozenset(permutations(ids))
    queue = deque([(initial(ids), all_orders)])
    seen = {all_orders}
    rows = binary_rows(ids)
    while queue:
        tree, legal = queue.popleft()
        for card in rows:
            out, expected = check_language(tree, legal, card)
            if expected and expected not in seen:
                seen.add(expected)
                queue.append((out, expected))
    print(f"n={len(ids)}: {len(seen)} reachable nonempty languages x all {len(rows)} rows")


def sampled_states(ids):
    actual = initial(ids)
    all_orders = frozenset(permutations(ids))
    rows = binary_rows(ids)
    states = [(actual, all_orders)]
    for case in range(24):
        # Feasible chains with random hidden orders generate nested and crossing rows.
        hidden = list(ids)
        RNG.shuffle(hidden)
        tree, allowed = actual, all_orders
        for _ in range(2 + case % 7):
            l, r = sorted(RNG.sample(range(len(ids)), 2))
            card = frozenset(hidden[l:r+1])
            tree, allowed = check_language(tree, allowed, card)
        states.append((tree, allowed))
    for tree, allowed in states:
        for card in rows:
            check_language(tree, allowed, card)
    print(f"n={len(ids)}: {len(states)} seeded feasible states x all {len(rows)} rows")


def check_cert(ids, cards, cert):
    data = {c.id: set(c.items) for c in cards}
    core = [c["id"] for c in cert["cards"]]
    if len(ids) <= 7:
        assert not any(all(interval(order, data[k]) for k in core) for order in permutations(ids))
    assert [r["drop"] for r in cert["repairs"]] == core
    for repair in cert["repairs"]:
        order, skip = repair["order"], repair["drop"]
        assert len(order) == len(ids) and set(order) == set(ids)
        assert all(interval(order, data[k]) for k in core if k != skip)
        assert not interval(order, data[skip])


def small_certificates():
    ids = tuple("ABCD")
    rows = [s for s in binary_rows(ids) if 1 < len(s) < len(ids)]
    orders = list(permutations(ids))
    failures = 0
    for mask in range(1 << len(rows)):
        cards = [Card(str(i), tuple(sorted(row))) for i,row in enumerate(rows) if mask & (1 << i)]
        if not any(all(interval(order, c.items) for c in cards) for order in orders):
            check_cert(ids, cards, certificate(ids, cards))
            failures += 1
    print(f"n=4: {1 << len(rows)} distinct card families; verified all {failures} infeasible certificates")


def large():
    ids = [f"画{i}" for i in range(40)]
    tree = initial(ids)
    assert tree.count() == factorial(40)
    cards = []
    for i in range(39):
        card = Card(str(i), tuple(ids[i:i+2]))
        cards.append(card)
        tree = reduce_tree(tree, card.items)
        assert tree.count() == 2 * factorial(39-i)
    assert tree.frontier() in (ids, ids[::-1])
    cycle = cards + [Card("closing", (ids[0], ids[-1]))]
    assert solve(ids, cycle) is None
    cert = certificate(ids, cycle)
    assert len(cert["cards"]) == 40
    check_cert(ids, cycle, cert)
    print(f"n=40: initial {factorial(40)}; all 39 path prefix counts; final 2; 40/40 cycle deletion witnesses")


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, str(HERE / "gallery.py"), *map(str,args)],
                          input=stdin, text=True, capture_output=True, check=False)


def workflows():
    demo = cli("demo", "--json")
    assert demo.returncode == 0, demo.stderr
    data = json.loads(demo.stdout)
    assert [r["count"] for r in data] == [24,12,4,0]
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "saved.json"
        commands = ("p r 4 3 2 1\nadd red A B\nadd blue B C\nnodes\nq r.2\n"
                    f"save {shlex.quote(str(path))}\nquit\n")
        play = cli("play", stdin=commands)
        assert play.returncode == 0 and "操作未完成" not in play.stdout, play.stdout
        saved = json.loads(path.read_text())
        replay = json.loads(cli("run", path, "--json").stdout)
        assert replay[-1]["order"] == saved["order"]
        assert replay[-1]["count"] == 4
        assert "展墙 " + " ".join(saved["order"]) in play.stdout
        failure = cli("play", path, stdin="add ochre A C\nadd more A B\nisolate\ndrop blue\nquit\n")
        assert "挂法 0 种" in failure.stdout and "操作未完成" not in failure.stdout
        assert "挂法 4 种" in failure.stdout.split("展墙 ›")[-2]
        path.write_text('{"exhibits":[]}')
        assert cli("run", path).returncode == 2
        one = Gallery([{"id":"a b", "title":"同名"}])
        for i in range(40):
            one.add(str(i), ["a b"] if i % 2 else [])
        assert one.tree.count() == 1
        try:
            one.add("overflow", [])
        except ValueError:
            pass
        else:
            raise AssertionError("accepted card 41")
        for corrupt in ({"exhibits":[{"id":"a","title":"x"}]*2},
                        {"exhibits":[{"id":"a","title":"x"}]*41},
                        {"exhibits":[{"id":"a","title":"x"}],"cards":[{"id":"r","items":["z"]}]},
                        {"exhibits":[{"id":"a","title":"x"}],"order":["z"]}):
            path.write_text(json.dumps(corrupt))
            assert cli("run", path).returncode == 2
        nonmutating = cli("play", stdin="p r 1 1 1 1\nq r\nadd bad Z\nshow\nquit\n")
        assert nonmutating.stdout.count("操作未完成") == 3
        assert nonmutating.stdout.count("挂法 24 种") == 2
        game,_ = load(SAMPLE)
        game.add("duplicate", ["A","B"])
        game.drop("赭红")
        assert game.tree is None  # a second copy makes a full-wall repair impossible
        game.isolate()
        game.drop("duplicate")
        assert game.tree.count() == 4
    print("CLI: JSON timeline, P/Q moves, save/reopen, conflict isolation, full-wall deletion, invalid inputs, 1/40 limits")


if __name__ == "__main__":
    for size in range(1, 6):
        complete_states("ABCDEFG"[:size])
    for size in (6,7):
        sampled_states("ABCDEFG"[:size])
    small_certificates()
    large()
    workflows()
    print("PASS")
