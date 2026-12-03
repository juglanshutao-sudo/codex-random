"""Check per-request attribution against known time windows and handoff histories."""
from contextlib import redirect_stdout
from io import StringIO
from explain import account, explain_request
from rank import bundle
from script_io import read_json
from verify import exercise, failures, task


def read(case):
    return read_json(f"evidence/{case}.replay.json")


def main():
    nested = read("pintos-nest")
    off = account(nested["off"], "H", "B", 1)
    on = account(nested["on"], "H", "B", 1)
    assert off["totals"] == {"holder": 4, "other": 3}
    assert on["totals"] == {"holder": 4, "other": 0}
    assert [(s["start"], s["end"], s["step"]["cpu"]) for s in off["segments"]] == [
        (2, 5, "X"), (5, 7, "L"), (7, 9, "M")]
    assert [len(s["step"]["path"]) for s in on["segments"]] == [2, 1]
    print("nested 7=3+2+2 and 4=2+2; correct holders and paths")

    # Vary only X demand. The other tally grows on the off side; both holder totals remain 4.
    nested["script"]["jobs"][-1]["script"][0][1] = 6
    longer = bundle(nested["script"])
    for mode, other in (("off", 6), ("on", 0)):
        assert account(longer[mode], "H", "B", 1)["totals"] == {"holder": 4, "other": other}
    print("X duration 3 -> 6; off outside-chain time 3 -> 6, on remains 0")

    priority_above_donor = exercise(
        task("L", 0, 1, ["lock", "A"], ["cpu", 4], ["unlock", "A"]),
        task("H", 1, 5, ["lock", "A"], ["unlock", "A"]),
        task("X", 2, 9, ["cpu", 2]))
    for mode in ("off", "on"):
        assert account(priority_above_donor[mode], "H", "A", 1)["totals"] == {"holder": 3, "other": 2}
    print("higher-priority X still uses 2 outside-chain ticks with PI on")

    rec = exercise(task("L", 0, 1, ["lock", "A"], ["cpu", 2], ["unlock", "A"]),
                   task("H", 1, 8, ["lock", "A"], ["unlock", "A"], ["lock", "A"],
                        ["unlock", "A"]))
    for mode in ("off", "on"):
        assert account(rec[mode], "H", "A", 1)["outcome"] == "handoff"
        assert account(rec[mode], "H", "A", 2) == dict(outcome="immediate", at=2)
    failures(lambda: explain_request(rec, "H", "A", 3))
    failures(lambda: explain_request(rec, "missing", "A", 1))
    print("repeated acquire aligned by script occurrence; rejected impossible request")

    # Zero-time handoff differs from an open interval of the same observed length.
    same_tick = exercise(task("L", 0, 0, ["lock", "A"], ["cpu", 1], ["unlock", "A"]),
                         task("H", 1, 2, ["lock", "A"], ["unlock", "A"]))
    zero = account(same_tick["on"], "H", "A", 1)
    assert (zero["outcome"], zero["start"], zero["end"]) == ("handoff", 1, 1)
    delayed_cycle = exercise(task("L", 0, 1, ["lock", "A"], ["cpu", 2], ["lock", "B"],
                                  ["unlock", "B"], ["unlock", "A"]),
                             task("H", 1, 5, ["lock", "B"], ["lock", "A"], ["unlock", "A"],
                                  ["unlock", "B"], ["lock", "C"], ["unlock", "C"]))
    for mode in ("off", "on"):
        a = account(delayed_cycle[mode], "H", "A", 1)
        assert (a["outcome"], a["cutoff"], a["totals"]) == ("open", 2, {"holder": 1, "other": 0})
        assert account(delayed_cycle[mode], "H", "C", 1)["outcome"] == "unreached"
    with redirect_stdout(StringIO()) as silence:
        explain_request(delayed_cycle, "H", "A", 1)
    assert "已观察 1 拍" in silence.getvalue() and "拍数差" not in silence.getvalue()
    assert account(read("recursive")["off"], "J", "A", 2)["outcome"] == "recursive-lock"
    print("observed-open, zero-length handoff, recursive rejection and unreached request distinguished")


if __name__ == "__main__":
    main()
