"""Run both the calculation tests and the real offline CLI with temporary outputs."""
from pathlib import Path
import csv
import hashlib
import io
import json
import math
import shutil
import subprocess
import tempfile
from verify_layout import verify_layout

ROOT = Path(__file__).resolve().parent
NODE = shutil.which("node")
if not NODE:
    raise SystemExit("Node.js 18+ is required. Run node --version after installing it.")


def run(*args, ok=True):
    proc = subprocess.run([NODE, *map(str, args)], cwd=ROOT, capture_output=True,
                          encoding="utf-8", timeout=30)
    if (proc.returncode == 0) != ok:
        raise AssertionError((proc.args, proc.returncode, proc.stderr, proc.stdout))
    return proc


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def main():
    print(run("test-core.cjs").stdout, end="")
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        shutil.copytree(ROOT / "examples", work / "inputs")
        manifest = work / "inputs/two-leaf.json"
        cli = "leafcast.cjs"
        def inspect(file):
            return json.loads(run(cli, "inspect", file, "--format", "json").stdout)
        bench = inspect(manifest)
        require(bench["total"]["stock_ml"] == 20, "20 mL bath")
        require(bench["status"] == "draft", "draft label")
        for item in bench["source_sha256"]:
            expected = hashlib.sha256((manifest.parent / item["name"]).read_bytes()).hexdigest()
            require(item["sha256"] == expected, "source digest")
        sheet = work / "issue.txt"
        run(cli, "issue", manifest, "--by", "验收员", "--out", sheet)
        original = sheet.read_bytes()
        require("签发  验收员" in original.decode("utf-8"), "signature")
        collision = run(cli, "issue", manifest, "--by", "B", "--out", sheet, ok=False)
        require("已存在" in collision.stderr and sheet.read_bytes() == original, "keep signed sheet")
        csvout = run(cli, "issue", manifest, "--by", "验收员", "--format", "csv").stdout
        rows = list(csv.DictReader(io.StringIO(csvout)))
        require([float(row["stock_ml"]) for row in rows] == [8, 12, 20], "CSV allocation")
        require(rows[-1]["kind"] == "TOTAL" and rows[-1]["status"] == "issued", "CSV status")
        paper = inspect(work / "inputs/futernick.json")
        require(math.isclose(paper["total"]["stock_ml"], 163.2), "published example")
        oversized = work / "inputs/over-capacity.json"
        require(inspect(oversized)["capacity"]["remaining_cm2"] == -12, "36 / 24 cm²")
        for fmt in ("sheet", "csv", "json", "svg"):
            target = work / ("over." + fmt)
            invalid = run(cli, "issue", oversized, "--by", "B", "--format", fmt, "--out", target, ok=False)
            require("capacity" in invalid.stderr and not target.exists() and not invalid.stdout, fmt)
            diagnostic = run(cli, "inspect", oversized, "--format", fmt).stdout
            require("36" in diagnostic and "24" in diagnostic, "draft diagnostic " + fmt)
        model = json.loads(manifest.read_text(encoding="utf-8"))
        model["frame"]["width_cm"] = 40
        manifest.write_text(json.dumps(model), encoding="utf-8")
        bad = work / "bad.txt"
        failed = run(cli, "issue", manifest, "--by", "B", "--out", bad, ok=False)
        require("check_x" in failed.stderr and not bad.exists(), "failed calibration writes nothing")
        model["frame"]["width_cm"] = 4
        del model["leaves"][1]["review"]
        manifest.write_text(json.dumps(model), encoding="utf-8")
        require(inspect(manifest)["status"] == "draft", "open incomplete draft")
        rejected = run(cli, "issue", manifest, "--by", "B", "--out", bad, ok=False)
        require("叶 13r" in rejected.stderr and not bad.exists(), "unsigned leaf")
        model["leaves"][1]["review"] = {"by":"验收员", "note":"核对黑底与损区后修复。"}
        manifest.write_text(json.dumps(model), encoding="utf-8")
        run(cli, "issue", manifest, "--by", "B", "--out", bad)
        require(bad.is_file(), "repair and reissue")
        verify_layout(work, run, require)
    print("CLI PASS | 8 + 12 = 20 mL | literature 163.2 mL | digests, exports, rejection, recovery")


if __name__ == "__main__":
    main()
