"""Round-trip huge decimal weights through the actual solver and verification CLIs."""
import argparse
import hashlib
import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def roundtrip(out, digits, separate):
    word = "9" * digits
    second = int(separate)
    graph = ('{"n":%d,"edges":[{"id":"lo","u":0,"v":0,"w":-%s},'
             '{"id":"hi","u":%d,"v":%d,"w":%s}]}\n' % (second+1, word, second, second, word))
    folder = out / f"{digits}-digits-{'separate' if separate else 'parallel'}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "graph.json"
    path.write_text(graph, encoding="utf8")
    def execute(script, *files):
        return subprocess.run([sys.executable, "-B", str(ROOT / script), *files],
                              cwd=folder, check=True, capture_output=True, text=True).stdout
    raw = execute("solve.py", "graph.json")
    (folder / "certificate.json").write_text(raw, encoding="utf8")
    verify_output = execute("verify.py", "graph.json", "certificate.json")
    (folder / "check.json").write_text(verify_output, encoding="utf8")
    # Independent parser: preserve full decimal mantissas without changing the
    # parent's interpreter digit cap, even if the solver changed its JSON schema.
    cert = json.loads(raw, parse_int=Decimal)
    verification = json.loads(verify_output, parse_int=Decimal)
    d = 10**digits - 1
    assert int(cert["mean"][0]) == -d and cert["mean"][1] == 1
    assert cert["slack"]["lo"] == 0 and int(cert["slack"]["hi"]) == 2*d
    assert cert["potential"] == [0] * (second+1) and cert["cycle"] == ["lo"]
    assert verification["valid"] is True and int(verification["weight"]) == -d
    assert int(verification["mean"][0]) == -d and verification["edges_checked"] == 2
    return dict(input_digits=digits, vertices=second+1, returned_slack_digits=len(cert["slack"]["hi"].as_tuple().digits),
                exact_slack_matches_twice_input=True, verified_edges=int(verification["edges_checked"]),
                certificate_sha256=hashlib.sha256(raw.encode()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description="复现 4300 位输入与更长证书的双向 JSON 交换")
    parser.add_argument("--output", required=True, type=Path)
    out = parser.parse_args().output.resolve()
    rows = [roundtrip(out, digits, separate) for digits in (4300, 5200) for separate in (False, True)]
    raw = json.dumps(rows, indent=2)
    (out / "summary.json").write_text(raw + "\n", encoding="utf8")
    print(raw)


if __name__ == "__main__":
    main()
