"""V2 black-box checks against the independent reviewer's source."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def query(source, point, expected=0):
    command = [sys.executable, "-B", str(HERE / "cli.py"), str(HERE / source), "--explain", point, "--json"]
    run = subprocess.run(command, capture_output=True, text=True)
    assert run.returncode == expected, (run.returncode, run.stderr)
    return json.loads(run.stdout)


def main():
    source = "reviews/systems-v1.scm"
    same = query(source, "3:50")
    assert same["status"] == "same"
    for mode in same["modes"]:
        assert [r["target"]["origin"] for r in mode["rows"]] == ["e1", "e3"]
        assert [r["target"]["at"] for r in mode["rows"]] == ["3:27", "3:27"]
        assert len({r["target"]["id"] for r in mode["rows"]}) == 2
    diff = query(source, "6:19")
    assert diff["status"] == "different"
    rows = [m["rows"][0] for m in diff["modes"]]
    assert [r["target"]["at"] for r in rows] == ["5:16", "3:27"]
    assert rows[0]["via"] == ["e2.x", "e1.a"]
    assert [f["at"] for f in rows[0]["calls"]] == ["6:15", "3:41"]
    assert query(source, "6:21")["modes"] == diff["modes"]
    assert query(source, "2:1", 1)["status"] == "no-match"
    err = query("examples/unbound.scm", "2:20", 2)
    assert err["status"] == "different"
    assert [m["rows"][0]["kind"] for m in err["modes"]] == ["error", "read"]
    assert query(source, "3:28")["modes"][0]["rows"][1]["kind"] == "bind"
    print("PASS 3:50 -> e1/e3 and two identities at 3:27; 6:19 -> 5:16 / 3:27")
    print("PASS interior columns; binder query; no-match exit 1; unbound vs read exit 2")


if __name__ == "__main__":
    main()
