"""Check an external producer's real reference-document workflow."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    file = Path(tmp) / "handback.odt"
    reference = Path(tmp) / "reference.odt"
    reference.write_bytes(subprocess.check_output(["pandoc", "--print-default-data-file=reference.odt"]))
    subprocess.run(["pandoc", "-f", "markdown", "-t", "odt",
                    "--reference-doc", str(reference),
                    "-o", str(file)], input="# 堤岸复测\n\n今天复核第一组刻度。\n", text=True, check=True)
    command = [sys.executable, "-B", str(root / "style_descent.py")]
    listed = json.loads(subprocess.check_output([*command, "list", file, "--json"]))
    assert listed[1]["text"] == "今天复核第一组刻度。"
    traced = json.loads(subprocess.check_output([*command, "inspect", file, "2", "--json"]))
    print(subprocess.check_output(["pandoc", "--version"], text=True).splitlines()[0])
    print(json.dumps({"external_paragraph": traced["paragraph"], "chain": traced["chain"],
                      "issues": traced["issues"]}, ensure_ascii=False, indent=2))
