"""Fresh CLI round trips, plus producer-only operation counts for the same inputs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import completion
from spec import read_json


def cli(*args, expect=0):
    p = subprocess.run([sys.executable, "-B", str(ROOT / "forge.py"), *map(str, args)],
                       capture_output=True, text=True)
    assert p.returncode == expect, (p.returncode, p.stdout, p.stderr)
    return p.stdout if not expect else p.stderr.strip()


def work(call):
    original_overlaps = completion.overlaps
    original_normalize = completion.normalize
    count = {"peaks": 0, "tail_steps": 0}

    def count_peaks(*args):
        for p in original_overlaps(*args):
            count["peaks"] += 1
            yield p

    def count_steps(*args):
        path, end, done = original_normalize(*args)
        count["tail_steps"] += len(path)
        return path, end, done

    with patch.object(completion, "overlaps", count_peaks), patch.object(completion, "normalize", count_steps):
        rep = call()
    # Queries are re-solved under the final rule set after either computation.
    count["tail_steps"] -= sum(len(q["trace"]) for q in rep["queries"])
    return count


def measure(name, field, cutoff, directory):
    source = ROOT / "examples" / (name + ".json")
    old, chk, result, full = [directory / (n+".json") for n in ("old","chk","out","full")]
    raw = read_json(source)
    inp = {**raw, "limits": {**raw.get("limits",{}), field:cutoff}}
    old.write_text(json.dumps(inp))
    cli("run", old, "-o", chk)
    partial = read_json(chk)
    cli("run", source, "-o", full)
    fresh = read_json(full)
    assert partial["reason"] == field and fresh["status"] == "closed"
    target = fresh["input"]["limits"][field]
    cli("resume", chk, "--against", old, "--"+field.replace("_","-"), target, "-o", result)
    verified = json.loads(cli("verify", result, "--against", source))
    assert result.read_bytes() == full.read_bytes()
    assert cli("explain", result) == cli("explain", full)
    full_work = work(lambda: completion.complete(raw))
    extra_work = work(lambda: completion.resume(partial, {field:target}, inp))
    assert extra_work["tail_steps"] == full_work["tail_steps"]-partial["used"]["steps"]
    assert extra_work["peaks"] == full_work["peaks"]-partial["used"]["peaks"]
    print(name, field, cutoff, "old", partial["used"], "from scratch", full_work,
          "resume", extra_work, "final closed peaks", verified["final_closed_peaks"],
          "identical SHA256", hashlib.sha256(full.read_bytes()).hexdigest())


def main():
    with TemporaryDirectory(prefix="overlap-forge-resume-") as tmp:
        directory = Path(tmp)
        for case in (("chain","steps",16), ("chain","new_rules",1), ("chain","rule_length",1),
                     ("containment","peaks",11), ("self","steps",1)):
            measure(*case, directory)
        old = ROOT / "examples/half-peak.json"
        checkpoint = ROOT / "evidence/v3/mid-steps.json"
        print("verified mid-peak")
        print(cli("explain", checkpoint, "--against", old).strip())
        report = read_json(checkpoint)
        report["rounds"][-1]["visits"][-1]["traces"][1][0][1] += 1
        bad = directory / "corrupt.json"
        target = directory / "output.json"
        target.write_text("prior output")
        for label, data in (("empty file",""), ("null report","null"), ("empty object","{}"),
                            ("malformed input","["), ("changed partial trace",json.dumps(report))):
            bad.write_text(data)
            msg = cli("resume", bad, "--steps", 2000, "-o", target, expect=2)
            assert target.read_text() == "prior output"
            print(label, "exit 2, destination preserved", msg)
        bad.write_text("null")
        msg = cli("resume", checkpoint, "--steps", 2000, "--against", bad, expect=2)
        print("null external binding", msg)
        print("closed report", cli("resume", ROOT / "evidence/chain-report.json", "--steps", 2001, expect=2))
        # Move twice while the same peak is still open.
        p15, p16, p17 = (directory / (n+".json") for n in ("p15","p16","p17"))
        spec = read_json(old)
        spec["limits"]["steps"] = 15
        bad.write_text(json.dumps(spec))
        cli("run", bad, "-o", p15)
        cli("resume", p15, "--steps", 16, "-o", p16)
        cli("resume", p16, "--steps", 17, "-o", p17)
        assert p16.read_bytes() == checkpoint.read_bytes()
        spec["limits"]["steps"] = 17
        bad.write_text(json.dumps(spec))
        cli("run", bad, "-o", target)
        assert p17.read_bytes() == target.read_bytes()
        print("multi-hop totals", [read_json(p)["used"] for p in (p15,p16,p17)])


if __name__ == "__main__":
    main()
