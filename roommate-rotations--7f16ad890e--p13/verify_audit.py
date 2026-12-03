"""Exercise certificate validation independently of the solver's chosen trajectory."""
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from audit import audit
from bench import profile_at
from irving import solve
from oracle import enumerate_stable
from roommates import load

HERE = Path(__file__).resolve().parent


def rejected(profile, trace, fragment):
    try:
        audit(profile, trace)
    except ValueError as exc:
        assert fragment in str(exc), (fragment, exc)
        print("Rejected:", exc)
    else:
        raise AssertionError("invalid certificate accepted")


def run():
    profile = load(HERE / "samples/even-cycle.json")
    trace = load(HERE / "evidence/stable.trace.json")
    # This exposed rotation produces the other stable matching. Neither order
    # of unordered edges nor choice of exposed rotation is fixed by the theorem.
    alternate = deepcopy(trace)
    alternate["events"][-1] = {"kind":"rotation", "tail":[],
                               "cycle":[["B","C","A"],["D","A","C"]],
                               "deleted":[["C","B"],["D","A"]]}
    alternate["result"]["pairs"] = [["D","C"],["A","B"]]
    with patch("irving.solve", side_effect=AssertionError("unexpected solver call")):
        assert audit(profile, alternate, "B")["status"] == "stable"
    assert trace["result"] != alternate["result"]
    assert alternate == load(HERE / "samples/alternate.trace.json")
    reordered = deepcopy(alternate)
    reordered["events"][0], reordered["events"][1] = reordered["events"][1], reordered["events"][0]
    assert audit(profile, reordered)["status"] == "stable"
    print("Independent verifier accepted the other exposed cycle, a different stable pairing and a different free sender order.")

    for field, value, expected in [
        ("deleted", [["B","C"]], "缺少"),
        ("deleted", [["B","C"],["A","D"],["A","B"]], "多出"),
        ("deleted", [["C","B"],["B","C"]], "重复删边"),
        ("cycle", [["B","C","D"],["D","A","C"]], "次选"),
        ("tail", ["A"], "表尾"),
        ("tail", ["D"], "重复提议人"),
    ]:
        bad = deepcopy(alternate)
        bad["events"][-1][field] = value
        rejected(profile, bad, expected)
    bad = deepcopy(trace)
    bad["events"][0]["displaced"] = "D"
    rejected(profile, bad, "被替代者")
    bad = deepcopy(trace)
    bad["events"].insert(1, {"kind":"phase1-complete"})
    rejected(profile, bad, "第一阶段尚未完成")
    bad = deepcopy(trace)
    bad["events"].pop()
    rejected(profile, bad, "确定前终止")
    bad = deepcopy(trace)
    bad["result"]["pairs"] = alternate["result"]["pairs"]
    rejected(profile, bad, "单元素表")
    bad = deepcopy(trace)
    bad["profile"]["A"].reverse()
    rejected(profile, bad, "外部原表")
    odd = load(HERE / "samples/odd-cycles.json")
    failed = load(HERE / "evidence/impossible.trace.json")
    bad = deepcopy(failed)
    bad["result"]["phase"] = 1
    rejected(odd, bad, "结论中的空表")
    bad = deepcopy(failed)
    bad["events"].append(bad["events"][-1])
    rejected(odd, bad, "空表出现后")
    for p in odd:
        row = audit(odd, failed, p)["row"]
        assert set(row["remaining"]) | {cut["candidate"] for cut in row["cuts"]} == set(odd[p])
        assert len(row["remaining"]) + len(row["cuts"]) == len(odd[p])
        for cut in row["cuts"]:
            original = odd[cut["receiver"]]
            assert original.index(cut["kept"]) + 1 == cut["kept_original_rank"]
            assert original.index(cut["cut"]) + 1 == cut["cut_original_rank"]
            assert cut["kept_original_rank"] < cut["cut_original_rank"]
    print("All six participants' candidate histories partition their original rows; ranks verified.")

    count, impossible = 0, 0
    names = "ABCD"
    for rows in product(*(permutations(q for q in names if q != p) for p in names)):
        profile = {p: list(row) for p, row in zip(names, rows)}
        report = solve(profile)
        checked = audit(profile, report)
        truth = enumerate_stable(profile)["solutions"]
        assert (checked["status"] == "stable") == bool(truth)
        count += 1
        impossible += not truth
    print(f"All {count} four-person profiles verified against enumeration, {impossible} impossible.")
    for n in [12, 64, 128, 256, 512]:
        profile = profile_at(n)
        checked = audit(profile, solve(profile), "人0000")
        row = checked["row"]
        assert len(row["remaining"]) + len(row["cuts"]) == n - 1
        print(f"n={n} {checked['status']}, rotations={checked['rotations']}, deleted={checked['deleted_edges']}")
    args = [sys.executable, "-B", str(HERE / "roommates.py"), "audit", str(HERE / "samples/even-cycle.json")]
    for path, expected in [("samples/alternate.trace.json", 0), ("evidence/impossible.trace.json", 2)]:
        run = subprocess.run([*args, str(HERE / path)], capture_output=True)
        assert run.returncode == expected, (run.returncode, run.stderr)
    print("Actual CLI accepted an alternate proof and rejected a certificate for a different input.")


if __name__ == "__main__":
    run()
