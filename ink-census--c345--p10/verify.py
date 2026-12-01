"""Forward stock-ledger enumeration, compared with the game's backward search."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from press import SHIFTS, Shop, State, describe

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"


def forward(spec):
    # Keep the physical loose type bag as explicit, sorted text in this oracle.
    total = spec["supply"]
    layers = [{(tuple(), "", "".join(sorted(total)))}]
    rows = spec["orders"]
    for t in range(1, spec["watches"] + 1):
        future = set()
        for forms, delivered, loose in layers[-1]:
            future.add((forms, delivered, loose))  # wait
            bag = Counter(loose)
            assert Counter("".join(forms) + loose) == Counter(total)
            assert len(forms) <= spec["racks"]
            for form in forms:
                future.add((tuple(w for w in forms if w != form), delivered,
                            "".join(sorted(loose + form))))
            for ident, word, _, opens, closes, _ in rows:
                if ident in delivered or t > closes:
                    continue
                if word in forms and opens <= t:
                    future.add((forms, "".join(sorted(delivered + ident)), loose))
                if word not in forms and len(forms) < spec["racks"]:
                    needs = Counter(word)
                    if all(bag[ch] >= n for ch, n in needs.items()):
                        future.add((tuple(sorted((*forms, word))), delivered,
                                    "".join(sorted((bag - needs).elements()))))
        layers.append(future)
    payouts = {row[0]: row[-1] for row in rows}
    scores = set()
    for forms, delivered, loose in layers[-1]:
        assert Counter("".join(forms) + loose) == Counter(total)
        scores.add(sum(payouts[ident] for ident in delivered) - 2 * len(forms))
    return [len(layer) for layer in layers], sorted(scores)


def certificate():
    proof = {}
    for key, spec in SHIFTS.items():
        shop = Shop(key)
        counts, scores = forward(spec)
        solve = shop.solver()
        state = State()
        best, _, _ = solve(state)
        assert best == scores[-1] >= shop.target
        assert scores[0] < shop.target
        assert solve.cache_info().currsize == sum(counts)
        moves = []
        while state.watch <= shop.last:
            _, _, action = solve(state)
            moves.append({"刻": state.watch, "动作": action, "说明": describe(shop, action)})
            assert action == shop.interpret(state, action)
            state = shop.advance(state, action)
        assert shop.net(state) == best
        proof[key] = {"总状态数": sum(counts), "逐层状态数": counts, "可达净分": scores,
                      "过关线": shop.target, "最优净分": best, "路线": moves}
    return proof


def invoke(*args, stdin=""):
    return subprocess.run([sys.executable, "-B", str(ROOT / "game.py"), *map(str, args)],
                          input=stdin, text=True, capture_output=True, cwd=ROOT)


def check_cli():
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "半班 存档.json"
        for run, result in [("win", "交班成功"), ("loss", "交班未达标")]:
            first = invoke("--record", path, stdin=(EVIDENCE / (run + ".in")).read_text())
            assert first.returncode == 0 and result in first.stdout
            assert first.stdout == (EVIDENCE / (run + ".txt")).read_text()
            assert path.read_bytes() == (EVIDENCE / (run + ".json")).read_bytes()
        demo = invoke("--replay", EVIDENCE / "win.json")
        assert demo.returncode == 0 and demo.stdout == (EVIDENCE / "replay.txt").read_text()
        error = invoke("--load", Path(temp) / "absent.json")
        assert error.returncode and "Traceback" not in error.stderr
        # A command that cannot print yet, a malformed command, and an advisory
        # all leave the clock untouched. Test the actual interactive save path.
        first = invoke(stdin=f"set A\nprint B\nset\nhint\nsave {path}\nquit\n")
        assert first.returncode == 0 and first.stdout.count("未动钟") == 2
        assert "师傅批注" in first.stdout
        assert json.loads(path.read_text())["actions"] == ["set A"]
        resume = invoke("--load", path, "--record", path,
                        stdin="print A\nstrip B\nset C\nprint C\nstrip C\nquit\n")
        assert resume.returncode == 0 and "净分 16" in resume.stdout
        data = json.loads(path.read_text())
        for corrupt in [dict(data, actions=["print B"]), dict(data, format=True),
                        dict(data, sheet_sha256="other"), dict(data, shift=[])]: 
            path.write_text(json.dumps(corrupt))
            failed = invoke("--replay", path)
            assert failed.returncode and "Traceback" not in failed.stderr
        for key in ["fair", "library"]:
            shop = Shop(key)
            plan = [s["动作"] for s in CERT[key]["路线"]]
            result = invoke("--shift", key, stdin="\n".join(plan + ["quit"]))
            assert result.returncode == 0 and "交班成功" in result.stdout


def check_shortage():
    shop = Shop("library")
    state = shop.advance(State(), "set A")
    assert shop.available(state)["人"] == 0
    try:
        shop.interpret(state, "排 E")
    except ValueError as error:
        assert "人×2" in str(error)
    else:
        raise AssertionError("arranged type was available twice")
    shop = Shop("spring")
    state = shop.advance(State(), "set A")
    state = shop.advance(state, "print A")
    assert shop.interpret(state, "印 B") == "print B"
    state = shop.advance(state, "wait")
    assert "print B" not in shop.actions(state)


if __name__ == "__main__":
    CERT = certificate()
    if sys.argv[1:] == ["--certificate"]:
        print(json.dumps(CERT, ensure_ascii=False, indent=2))
        raise SystemExit()
    assert CERT == json.loads((EVIDENCE / "certificate.json").read_text())
    v0 = subprocess.run([sys.executable, "-B", str(EVIDENCE / "v0.py")],
                        capture_output=True, text=True, check=True)
    assert v0.stdout == (EVIDENCE / "v0.txt").read_text()
    check_shortage()
    check_cli()
    for key, record in CERT.items():
        print(f"{key}: {record['总状态数']} states; optimal {record['最优净分']}; target {record['过关线']}")
    print("PASS: V0, forward ledger, backward solver, legal routes, CLI win/loss, resume and replay.")
