import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(name, widths, group, fmt="json", data=None):
    path = "-" if name == "-" else str(ROOT / "examples" / (name + ".json"))
    return subprocess.run([sys.executable, str(ROOT / "doclayout.py"), path, "-w", widths,
                           "-g", group, "-f", fmt], input=data, capture_output=True, check=True).stdout


def main():
    checks = {}
    for widths, previous, tag, interval in [("1..8", 6, "close", "adjacent"),
                                           ("1,7", 1, "left", "sampled")]:
        data = json.loads(run("closing-suffix", widths, "args"))
        last = data["changes"][-1]
        assert (last["previous_width"], last["width"], last["interval"]) == (previous, 7, interval)
        assert last["previous_witness"]["source"] == tag and last["witness"]["reason"] == "end"
        assert data["results"][-1]["text"] == "(aa bb)"
        assert tag.encode() in run("closing-suffix", widths, "args", "table")
        checks[widths] = last
    inherited = json.loads(run("report-call","53,54","json-args"))["changes"][-1]
    assert inherited["before"] == "flat" and inherited["after"] == "flat*"
    assert inherited["previous_witness"]["reason"] == "newline" and inherited["witness"] is None
    checks["inherited"] = inherited
    hard = {"op":"group", "id":"h", "doc":{"op":"concat", "items":[{"op":"text","s":"abc"},
            {"op":"hardline","id":"must"},{"op":"text","s":"d"}]}}
    report = json.loads(run("-", "3..6", "h", data=json.dumps(hard).encode()))
    assert len(report["changes"]) == 1 and report["changes"][0]["witness"]["reason"] == "hardline"
    assert all(r["text"] == "abc\nd" for r in report["results"])
    checks["hardline"] = report["changes"][0]
    print(json.dumps(checks,indent=2))


if __name__ == "__main__":
    main()
