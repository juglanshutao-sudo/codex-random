"""Check selecting each end of two nested substitutions and the resulting failure path."""
from verify_positions import query


def main():
    f = "reviews/systems-v1.scm"
    report = query(f, "6:19")
    rows = [m["rows"][0] for m in report["modes"]]
    for row, inner_use in zip(rows, ("2:23", "4:27")):
        hops = row["route_steps"]
        assert [(h["formal_at"], h["use_at"], h["actual_at"]) for h in hops] == [
            ("2:17" if inner_use == "2:23" else "4:21", inner_use, "3:47"), ("3:17", "3:47", "6:19")]
    head = query(f, "3:43")
    assert head["status"] == "different"
    assert [[r["target"]["at"] for r in m["rows"]] for m in head["modes"]] == [["2:11"]*2, ["4:15"]*2]
    hop = query(f, "3:47")
    assert [r["target"]["at"] for r in hop["modes"][0]["rows"]] == ["6:19", "6:31"]
    assert hop["modes"][0]["rows"][0]["reads"][0]["binding_at"] == "5:16"
    formals = query(f, "3:17")
    assert [r["target"]["at"] for r in formals["modes"][0]["rows"]] == ["6:19", "6:31"]
    defs = query(f, "2:12")
    assert len(defs["modes"][0]["rows"][0]["uses"]) == 2 and not defs["modes"][1]["rows"][0]["uses"]
    err = query("examples/unbound.scm", "2:21", 2)
    assert [m["rows"][0]["kind"] for m in err["modes"]] == ["error", "read"]
    runtime = query("examples/overflow.scm", "2:21", 2)
    assert all(r["rows"][0]["code"] == "integer-limit" for r in runtime["modes"])
    assert [[c["name"] for c in r["rows"][0]["calls"]] for r in runtime["modes"]] == [
        ["report", "amplify"], ["report", "amplify"]]
    branches = query("examples/route-shadow.scm", "4:26")
    assert branches["status"] == "different"
    rows = [m["rows"][0] for m in branches["modes"]]
    assert rows[0]["target"]["at"] == rows[1]["target"]["at"]
    assert rows[0]["calls"][-1]["definition_at"] != rows[1]["calls"][-1]["definition_at"]
    print("PASS common final binding reached through distinct shadowed macro definitions")
    print("PASS duty stamp 6:19: formal declaration / substitution use / actual expression for both hops")
    print("PASS macro call 3:43: definition site 2:11 or 4:15; macro declaration reverse usages 2 vs 0")
    print("PASS formal declaration and placeholder: both applications, resulting binding and compound actual positions")
    print("PASS interior unbound source column; evaluation overflow retains report > amplify stack")


if __name__ == "__main__":
    main()
