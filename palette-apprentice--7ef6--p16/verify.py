#!/usr/bin/env python3
"""Run contract tests and independently reconcile the published demonstration."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from engine import LAB_SCALE, rgb_to_lab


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


def verify_perceptual(directory, bundled):
    perceptual = directory / "perceptual"
    call("demo_lab.py", "--fixtures", directory, "--output", perceptual)
    published = bundled / "perceptual"
    lab_model = read(perceptual / "model.json")
    require(lab_model == read(published / "model.json"), "Lab model differs")
    summary = read(perceptual / "summary.json")
    require(summary == read(published / "summary.json"), "Lab comparison differs")
    require(lab_model["distance"] == "lab", "Lab distance was not saved")
    source = directory / "art" / "ember-observatory.png"
    fitted = directory / "lab-reference.png"
    call("palette.py", "apply", perceptual / "model.json", source, "-o", fitted)
    with Image.open(source) as original, Image.open(fitted) as exported:
        palette = exported.getpalette()
        old = np.rint(rgb_to_lab(np.asarray(original)) * LAB_SCALE).astype(np.int64)
        new = np.rint(rgb_to_lab(np.asarray(exported.convert("RGB"))) * LAB_SCALE).astype(np.int64)
    require(palette[:6] == [255, 191, 103, 16, 24, 38], "Lab PLTE locks changed")
    training_sse = sum((int(x) - int(y)) ** 2 for x, y in zip(old.flat, new.flat, strict=True))
    require(training_sse == lab_model["training"]["sse"], "Lab fitted loss and emitted loss differ")

    for folder, source_name in [("related", "wharflight.png"), ("distant", "glass-reef.png")]:
        source = directory / "art" / source_name
        report = read(perceptual / folder / "report.json")
        require(report == read(published / folder / "report.json"), f"{folder}: Lab report differs")
        require(report["target_is_reference"] is False, "Lab target repeats reference")
        for method, values in report["results"].items():
            path = perceptual / folder / values["file"]
            actual = emitted_sse(source, path)
            require(actual == values["rgb_sse"], f"unexpected Lab-assignment SSE: {folder}/{method}")
            with Image.open(path) as regenerated, Image.open(published / folder / path.name) as saved:
                require(regenerated.convert("RGB").tobytes() == saved.convert("RGB").tobytes(),
                        f"{folder}/{method}: published Lab-assignment output differs")
            print(f"{folder}/lab/{method}: emitted RGB SSE {actual:,}, "
                  f"mean ΔE76 {values['delta_e76_mean']:.6f}")

    for folder, item in summary.items():
        total = item["lab_closer_pixels"] + item["lab_farther_pixels"] + item["unchanged_pixels"]
        require(total == 192 * 112, f"{folder}: local error change does not cover all pixels")
    require(summary["related"]["lab"]["delta_e76_mean"] < summary["related"]["rgb"]["delta_e76_mean"],
            "related perceptual tradeoff changed")
    require(summary["related"]["lab"]["rgb_sse"] > summary["related"]["rgb"]["rgb_sse"],
            "related RGB tradeoff changed")
    with Image.open(perceptual / "distance-plate.png") as plate:
        plate.load()
        require(plate.size == (1304, 856), "Lab comparison plate dimensions changed")
    print("Lab readback, fixed-point reference loss and six Lab-assignment output errors verified.")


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
        verify_perceptual(directory, bundled)


if __name__ == "__main__":
    verify()
