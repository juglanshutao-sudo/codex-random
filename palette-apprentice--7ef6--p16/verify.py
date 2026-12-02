#!/usr/bin/env python3
"""Run contract tests and independently reconcile the published demonstration."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image


ROOT = Path(__file__).resolve().parent


def call(*args):
    return subprocess.check_output([sys.executable, *map(str, args)], cwd=ROOT, text=True)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def emitted_sse(input_path, output_path):
    with Image.open(input_path) as source, Image.open(output_path) as mapped:
        require(mapped.mode == "P" and mapped.size == source.size, str(output_path))
        original = source.convert("RGB").tobytes()
        emitted = mapped.convert("RGB").tobytes()
    return sum((before - after) ** 2 for before, after in zip(original, emitted, strict=True))


def verify():
    subprocess.run([sys.executable, "-m", "unittest", "-v", "test_palette"], cwd=ROOT, check=True)
    scalar_result = json.loads(call("v0_probe.py"))
    require(scalar_result == read(ROOT / "evidence" / "v0.json"), "V0 evidence disagrees")
    print("V0 analytic evidence reproduced.", flush=True)

    with TemporaryDirectory() as work:
        directory = Path(work)
        call("demo.py", "--output", directory)
        bundled = ROOT / "examples"
        model_name = Path("models/refitted.json")
        model = read(directory / model_name)
        require(model == read(bundled / model_name), "refitted model differs from published example")
        require(
            model["swatches"][:2] == [
                {"rgb": [255, 191, 103], "locked": True},
                {"rgb": [16, 24, 38], "locked": True},
            ],
            "locked swatches changed",
        )
        reference = directory / "art" / "ember-observatory.png"
        fit_render = directory / "fit.png"
        call("palette.py", "apply", directory / model_name, reference, "-o", fit_render)
        require(emitted_sse(reference, fit_render) == model["training"]["sse"], "reference SSE mismatch")
        require(
            (directory / "reopened.png").read_bytes()
            == (directory / "related" / "transfer.png").read_bytes(),
            "reopened apply differs from comparison transfer",
        )

        for folder, source_name in [("related", "wharflight.png"), ("distant", "glass-reef.png")]:
            report = read(directory / folder / "report.json")
            require(report == read(bundled / folder / "report.json"), f"{folder}: report differs")
            require(report["target_is_reference"] is False, f"{folder}: target repeated reference")
            source = directory / "art" / source_name
            for method, result in report["results"].items():
                output = directory / folder / result["file"]
                actual_sse = emitted_sse(source, output)
                require(result["rgb_sse"] == actual_sse, f"{folder}/{method}: emitted SSE mismatch")
                require(result["codebook_size"] == report["budget"] == 8, "budget mismatch")
                with Image.open(output) as regenerated, Image.open(bundled / folder / output.name) as saved:
                    require(regenerated.convert("RGB").tobytes() == saved.convert("RGB").tobytes(),
                            f"{folder}/{method}: published output differs")
                print(f"{folder}/{method}: emitted RGB SSE {actual_sse:,}, "
                      f"mean ΔE76 {result['delta_e76_mean']:.6f}")
            transfer = report["results"]["transfer"]["rgb_sse"]
            fixed = report["results"]["fixed_rgb_grid"]["rgb_sse"]
            require((transfer < fixed) == (folder == "related"), f"{folder}: baseline direction changed")
        with Image.open(directory / "comparison-plate.png") as plate:
            plate.load()
            require(plate.size == (1304, 852), "comparison plate layout dimensions changed")
        print("Reference SSE, reopened PNG identity, both locks and six emitted comparisons verified.")


if __name__ == "__main__":
    verify()
