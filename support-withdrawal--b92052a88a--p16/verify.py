"""Run repeatable CLI, proof, real-manifest, counterexample and locality checks."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def command(*args, fail=False):
    result = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=HERE,
                            capture_output=True, encoding="utf8")
    if fail:
        assert result.returncode == 2 and "error:" in result.stderr, result
        return
    assert result.returncode == 0, result.stderr
    return result.stdout


def recorded(file, *args):
    output = command(*args)
    assert (HERE / file).read_text(encoding="utf8") == output, file
    return output


def main():
    recorded("evidence/v0.json", "experiments/probe.py")
    recorded("examples/manifests.json", "experiments/manifest.py", "--from-capture",
             "evidence/manifest-fields.json")
    cli = "withdraw.py"
    model = "examples/eligibility.json"
    trace = json.loads(recorded("evidence/eligibility-trace.json", cli, "replay", model,
                                "--watch", "eligible"))["steps"]
    one, two = trace[:2]
    assert one["withdrawn"] == ["purchase"] and one["watched"][0]["lost_rules"] == ["paid"]
    assert two["withdrawn"] == ["eligible", "pass"] and "record" in two["retained"]
    assert two["watched"][0]["unrooted_cycles"] == [["eligible", "pass"]]
    assert two["suspect_rounds"] == [["eligible"], ["pass"]]
    initial = json.loads(command(cli, "explain", model, "eligible", "--at", "0"))
    assert [a["state"] for a in initial["alternatives"]] == ["requires_conclusion", "grounded", "grounded"]
    manifests = json.loads(recorded("evidence/manifests-trace.json", cli, "replay",
                                    "examples/manifests.json", "--watch", "certifi"))["steps"]
    assert manifests[0]["watched"][0]["kept_rules"] == ["httpcore/certifi"]
    assert manifests[1]["withdrawn"] == ["certifi", "h11", "httpcore"]
    with tempfile.TemporaryDirectory() as temp:
        log = Path(temp) / "log.json"
        result = json.loads(command(cli, "step", model, "add", "eligible", "--at", "2", "--save", log))
        assert result["added"] == ["eligible", "pass"]
        assert json.loads(command(cli, "explain", log, "eligible"))["direct"]
        saved = log.read_bytes()
        command(cli, "step", log, "disable", "issue", "--save", log, fail=True)
        assert log.read_bytes() == saved
        command(cli, "step", model, "enable", "unknown", "--save", Path(temp)/"bad", fail=True)
        command(cli, "replay", model, "--at", "-1", fail=True)
        invalid = Path(temp) / "invalid.json"
        invalid.write_text('{"roots":[],"rules":[{"id":"x","if":[],"then":"a"}]}')
        command(cli, "replay", invalid, fail=True)
    recorded("evidence/cost.csv", "experiments/trials.py", "cost")
    recorded("evidence/trials.csv", "experiments/trials.py")
    nested = "reviews/nested-support.json"
    recorded("evidence/revisions/v2-nested-before.json", cli, "explain", nested, "q", "--at", 0)
    trace = json.loads(recorded("evidence/revisions/v2-nested-replay.json", cli, "replay", nested,
                                "--watch", "q"))
    delta = trace["steps"][0]["watched"][0]["root_support_delta"]
    assert delta == {"complete": True, "lost": [["a"]], "kept": [["b"]], "gained": []}
    limited = json.loads(command(cli, "replay", nested, "--watch", "q", "--limit", 1))
    delta = limited["steps"][0]["watched"][0]["root_support_delta"]
    assert not delta["complete"] and delta["lost"] is None
    assert delta["before"]["stop_reason"] == "limit" and delta["after"]["complete"]
    command(cli, "cuts", nested, "q", "--budget", 0, fail=True)
    proof = json.loads(recorded("evidence/revisions/nested-b-proof.json", cli, "prove", nested, "q",
                                "--at", 0, "--root", "b"))
    assert proof["proof"]["z"]["rule"] == "rb" and proof["proof"]["q"]["rule"] == "last"
    command(cli, "prove", nested, "q", "--root", "a", fail=True)
    assert not json.loads(command(cli, "prove", nested, "q"))["derivable"]
    recorded("evidence/revisions/shared-cuts.json", cli, "cuts", "examples/shared-cuts.json", "badge", "--at", 0)
    recorded("evidence/revisions/support-cases.json", "experiments/support_cases.py")
    print("PASS: 1800 updates, 21600 explanation checks, locality, manifests, cyclic and nested "
          "support changes, proof replay, 500 exhaustive support/cut comparisons, 256-way "
          "alternatives, certified limits and file persistence.")



if __name__ == "__main__":
    main()
