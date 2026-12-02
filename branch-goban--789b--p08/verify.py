"""End-to-end sanity and regression checks for the documented CLI contract."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from goban import compare
from rules import LETTERS
from review import choose, history, replay
from sgftree import parse


def run(*args, status=0):
    p = subprocess.run([sys.executable, "goban.py", *map(str, args)],
                       capture_output=True, text=True)
    assert p.returncode == status, (args, p.stdout, p.stderr)
    return p.stdout if status < 2 else p.stderr


def states(data):
    return replay(parse(data)[0])


def main():
    lesson = Path("fixtures/ko-lesson.sgf")
    faults = Path("fixtures/fault-study.sgf")
    report = json.loads(run("audit", lesson))
    assert len(report["games"]) == 2
    parsed_lesson = states(lesson.read_bytes())
    game, rect = report["games"]
    assert list(map(len, report["games"])) == [13, 6]
    assert rect[-1]["board"] == ["XO..", "XO..", "X..."]
    assert rect[0]["properties"]["C"] == ["注释中的右括号 ] 与反斜线 \\ 。"]
    assert game[1]["capture"] == ["cc"] and game[4]["capture"] == ["cb"]
    assert game[8]["board"] == game[0]["board"] and game[8]["moves"] == 1
    assert game[4]["by_white"] == game[4]["by_black"] == 1
    assert game[11]["moves"] == 0 and game[11]["next"] == "W"
    assert "白回提" in run("show", lesson, "--at", "1.1")
    assert "摆题后落子" in run("show", lesson, "--at", "3")
    assert "choices" in run("show", lesson, "--at", "1.7", status=2)
    assert "unused" in run("show", lesson, "--at", "3.1", status=2)
    assert "unknown node" in run("show", lesson, "--at", "#0", status=2)
    assert "m5 B ac" in run("show", lesson, "--game", 2)
    print("2-game teaching collection: 19 nodes, 5 first-game leaves, shared root, nested choices and rectangular board verified")

    oracle_count = 0
    for oracle in json.loads(Path("evidence/sgfmill-1.1.1.json").read_text()):
        fixture = Path("fixtures") / oracle["file"]
        assert hashlib.sha256(fixture.read_bytes()).hexdigest() == oracle["sha256"]
        actual = json.loads(run("audit", fixture))["games"][oracle["game"] - 1]
        assert [{k: r[k] for k in ("id", "parent", "board")} for r in actual] == oracle["nodes"]
        oracle_count += len(actual)
    print(f"Sgfmill 1.1.1: independently parsed parent and board match at {oracle_count} nodes")

    bad = json.loads(run("audit", faults, status=1))
    assert bad == json.loads(Path("evidence/diagnostics.json").read_text())
    errors = {r["id"]:r["status"] for r in bad["games"][0] if r["status"] != "ok"}
    assert errors == {4:"simple_ko", 5:"blocked", 9:"occupied", 11:"setup_overlap",
                      12:"mixed_node", 13:"coordinate", 15:"suicide"}
    assert bad["games"][0][4]["cause"] == 4 and "board" not in bad["games"][0][4]
    assert "完好的兄弟变化" in run("show", faults, "--at", "7")
    print("16-node fault study: 6 localized errors, 1 blocked child, independent legal siblings usable")
    with TemporaryDirectory() as dirname:
        work = Path(dirname)
        whitespace = work / "typed.sgf"
        whitespace.write_bytes(b"(;FF[4]GN[First\r\nsecond]N[soft\\\nwrap]C[a\tb\n\rc])")
        ws = json.loads(run("audit", whitespace))["games"][0][0]["properties"]
        assert (ws["GN"], ws["N"], ws["C"]) == (["First second"], ["softwrap"], ["a b\nc"])
        for breaks in (b"\r\n\r", b"\n\r\n", b"\r\n\\\r\n\r", b"\n\r\\\r\n\n"):
            multiple = b"(;FF[4]GN[a"+breaks+b"b]C[a"+breaks+b"b])"
            props = states(multiple)[0].props
            assert props["GN"] == ["a  b"] and props["C"] == ["a\n\nb"]
        ws_out = work / "typed-export.sgf"
        run("extract", whitespace, ws_out)
        assert whitespace.read_bytes()[1:-1] in ws_out.read_bytes()
        comparison = json.loads(run("compare", lesson, "--at", "1.1", "--with", "1.2"))
        assert comparison == json.loads(Path("evidence/v4/variation-diff.json").read_text())
        legacy = json.loads(Path("evidence/variation-diff.json").read_text())
        assert comparison["shared_node"] == legacy["shared_node"]
        assert comparison["changed_points"] == legacy["changed_points"]
        for side in ("left", "right"):
            assert {k: comparison[side][k] for k in legacy[side]} == legacy[side]
        assert comparison["shared_node"] == 2 and comparison["left"]["line"] == [3, 4, 5]
        assert [(p["point"], p["left"], p["right"]) for p in comparison["changed_points"]] == [
            ("aa", ".", "O"), ("ee", "X", ".")]
        for left in range(1, len(game)+1):
            for right in range(1, len(game)+1):
                p, q = game[left-1], game[right-1]
                a = history(parsed_lesson, left)
                b = history(parsed_lesson, right)
                delta = compare(a, b)
                ancestors = {r.node.id for r in a}
                assert delta["shared_node"] == next(r.node.id for r in reversed(b) if r.node.id in ancestors)
                applied = [list(row) for row in p["board"]]
                for change in delta["changed_points"]:
                    x, y = map(LETTERS.index, change["point"])
                    assert applied[y][x] == change["left"]
                    applied[y][x] = change["right"]
                assert ["".join(row) for row in applied] == q["board"]
        run("compare", faults, "--at", "#1", "--with", "#5", status=2)
        print("Typed SGF whitespace, unchanged raw export, 169 ordered branch pairs and invalid comparison verified")
        for branch in ["1.1", "1.2", "2.1", "2.2", "3", "#2"]:
            output = work / f"line-{branch}.sgf"
            run("extract", lesson, output, "--at", branch)
            checked = json.loads(run("audit", output))["games"][0]
            original = states(lesson.read_bytes())
            route = history(original, choose(original, branch))
            assert [r["properties"] for r in checked] == [r.props for r in route]
            assert [r["board"] for r in checked] == [r.pos.rows() for r in route]
            assert all(len(r["children"]) <= 1 for r in checked)
            before = output.read_bytes()
            run("extract", lesson, output, "--at", "main", status=2)
            assert output.read_bytes() == before
        assert (work / "line-1.1.sgf").read_bytes() == Path("evidence/recapture.sgf").read_bytes()
        bad_path = work / "bad.sgf"
        run("extract", faults, bad_path, "--at", "#5", status=2)
        assert not bad_path.exists()
        bad_path.write_bytes(b"(;FF[4]C[unterminated)")
        assert "byte 22, line 1" in run("tree", bad_path, status=2)
    print("6 new line exports reopened: all properties/boards equal, refusal to overwrite and invalid-line guard verified")

    assert states(b"(;FF[4]SZ[52];B[ZZ])")[-1].pos.rows()[-1].endswith("X")
    assert states(b"(;FF[4]SZ[20];B[tt])")[-1].action == "B tt"
    assert states(b"(;FF[4]SZ[19];B[tt])")[-1].action == "B pass"
    assert states(b"(;FF[4]SZ[3]AW[aa][ca]AB[ab][cb];B[ba])")[-1].captured == ["aa","ca"]
    assert states(b"(;FF[4]AB[aa][aa])")[0].error == "setup_overlap"
    assert states(b"(;FF[4]CA[UTF-8]C[\xff])")[0].error == "encoding"
    assert states(b"(;FF[4]CA[Shift_JIS])")[0].error == "encoding"
    assert states(b"(;FF[4]C[caf\xe9])")[0].props["C"] == ["café"]
    assert states(b"(;FF[4];AB[aa];AW[aa];AE[aa])")[-1].pos.board[0] == 0
    assert states(b"(;FF[4];B[aa]B[ab])")[-1].error == "duplicate"
    assert states(b"(;FF[4];B[aa][ab])")[-1].error == "cardinality"
    assert states(b"(;FF[4];C[soft\\\r\nbreak])")[-1].props["C"] == ["softbreak"]
    assert len(states(b"(;FF[4]" + b"(;B[])" * 1800 + b")")) == 1801
    deep = b"(;FF[4]" + b"(;C[]" * 1500 + b")" * 1501
    assert len(states(deep)) == 1501
    print("Edge checks: 52×52, tt on both sides of 19, simultaneous captures, setup overwrite, codecs, escapes, broad and deep trees")


if __name__ == "__main__":
    main()
