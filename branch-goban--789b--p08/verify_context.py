"""V4 regressions for comparing legal continuations and isolating bad game headers."""
from dataclasses import replace
import json
from pathlib import Path

from rules import Fault
from verify import run, states


def compare(source, left, right):
    return json.loads(run("compare", source, "--at", f"#{left}", "--with", f"#{right}"))


def check(work):
    for name in ("ko-order", "ko-passes"):
        source = Path("fixtures") / f"{name}.sgf"
        game = json.loads(run("audit", source, status=1))["games"][0]
        assert game[3]["board"] == game[7]["board"]
        assert game[4]["status"] == "simple_ko"
        assert game[8]["status"] == "ok" and game[8]["capture"] == ["cb"]
        delta = compare(source, 4, 8)
        swap = compare(source, 8, 4)
        assert delta["shared_node"] == swap["shared_node"] == 1
        assert delta["changed_points"] == swap["changed_points"] == []
        for side, reverse, node, trace, forbidden in (
                ("left", "right", 4, [2, 3, 4], "cc"),
                ("right", "left", 8, [6, 7, 8], None)):
            endpoint = delta[side]
            assert endpoint == swap[reverse]
            assert endpoint["simple_ko_forbidden"] == forbidden
            assert (endpoint["node"], endpoint["line"], endpoint["next"], endpoint["moves"],
                    endpoint["prisoners_by_black"], endpoint["prisoners_by_white"]) == (
                        node, trace, "W", 3, 1, 0)
            exported = work / f"{name}-{node}.sgf"
            run("extract", source, exported, "--at", f"#{node}")
            reopened = json.loads(run("audit", exported))["games"][0]
            assert reopened[-1]["board"] == game[node - 1]["board"]
            endpoint_again = compare(exported, len(reopened), len(reopened))["left"]
            for key in ("simple_ko_forbidden", "next", "moves", "prisoners_by_black", "prisoners_by_white"):
                assert endpoint[key] == endpoint_again[key]
        refusal = work / f"{name}-refused.sgf"
        assert "simple_ko" in run("extract", source, refusal, "--at", "#5", status=2)
        assert not refusal.exists()
    print("V4: 2 transpositions, both comparison directions, 4 extracted endpoints reopened, 2 forbidden exports rejected")

    variants = states(b"(;FF[4]SZ[5]AB[bc][dc][cd]AW[bb][db][ca][cc];B[cb]"
                      b"(;C[keep history])(;PL[B])(;PL[W])(;AE[ee])(;W[]))")
    assert [r.pos.simple_ko_forbidden() for r in variants] == [
        None, "cc", "cc", None, "cc", None, None]
    swap_color = states(b"(;FF[4]SZ[5]AW[bc][dc][cd]AB[bb][db][ca][cc]PL[W];W[cb])")
    assert swap_color[-1].pos.next_player == "B"
    assert swap_color[-1].pos.simple_ko_forbidden() == "cc"
    # One prisoner does not guarantee ko. On a bare corner the opponent cannot recapture.
    one = states(b"(;FF[4]SZ[5]AW[aa]AB[ba];B[ab])")[-1]
    assert one.captured == ["aa"] and one.pos.simple_ko_forbidden() is None
    two = states(b"(;FF[4]SZ[3]AW[aa][ca]AB[ab][cb];B[ba])")[-1]
    assert two.captured == ["aa","ca"] and two.pos.simple_ko_forbidden() is None
    print("V4: next player, comment-only and setup nodes, pass, color reversal and non-ko captures verified")

    # Independent of candidate filtering: try every empty intersection with ko disabled,
    # then compare the resulting board with the actual predecessor.
    samples = [r.pos for r in variants + swap_color] + [one.pos, two.pos]
    for name in ("ko-order", "ko-passes", "ko-lesson", "fault-study"):
        samples.extend(r.pos for r in states(Path(f"fixtures/{name}.sgf").read_bytes()) if r.pos)
    tried = 0
    for pos in samples:
        free = replace(pos, previous=None)
        matching = []
        for point, occupied in enumerate(pos.board):
            if occupied:
                continue
            coord = pos.label(point)
            tried += 1
            try:
                after, _ = free.play(pos.next_player, coord)
            except Fault as err:
                assert err.code == "suicide"
                continue
            if after.board == pos.previous:
                matching.append(coord)
        forbidden = pos.simple_ko_forbidden()
        assert matching == ([forbidden] if forbidden is not None else [])
    print(f"V4: direct predecessor reconstruction across {tried} empty points in {len(samples)} positions")

    raw = Path("fixtures/invalid-charset-collection.sgf").read_bytes()
    split = raw.index(b")(") + 1
    corrupt, valid = raw[:split], raw[split:]
    for first in (True, False):
        path = work / f"collection-{first}.sgf"
        path.write_bytes(corrupt + valid if first else valid + corrupt)
        report = json.loads(run("audit", path, status=1))
        assert len(report["games"]) == 2
        error_game, ok_game = report["games"] if first else reversed(report["games"])
        assert [r["status"] for r in error_game] == ["encoding", "blocked"]
        assert [r["cause"] for r in error_game] == [1, 1]
        assert [r["status"] for r in ok_game] == ["ok", "ok"]
        assert ok_game[-1]["board"] == ["X..", "...", "..."]
        assert "X.." in run("show", path, "--game", 2 if first else 1)
    for invalid in (b"UTF-8\x00", b"UTF-8\x01", b"UTF-8\x7f", b"NONEXISTENT", b"\xff"):
        assert states(b"(;FF[4]CA[" + invalid + b"])")[0].error == "encoding"
    assert states(b"(;FF[4]CA[utf-8][ascii])")[0].error == "cardinality"
    print("V4: invalid charset and blocked descendants stay local in both game orders; unaffected game opens")


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as dirname:
        check(Path(dirname))
