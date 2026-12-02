"""Replay a real-image inspection, export, readback, and relative-angle check."""
import argparse
from pathlib import Path
import tempfile

from PIL import Image
from .estimate import MODEL, digest, estimate, load_model, load_page
from .research import dump
from .workflow import inspect, export


def run(source, output):
    model = load_model()
    image = load_page(source)
    with tempfile.TemporaryDirectory() as temp:
        run_dir = Path(temp)
        review = inspect(source, run_dir / "review", MODEL)
        base = review["source_skew_ccw_deg"]
        if base is None:
            raise ValueError("This probe requires an estimable reference image")
        confirmed = round(base, 1)
        final = export(source, run_dir / "review" / "review.json", run_dir / "export",
                       "Scripted replay", confirmed, "Exercise override using one-decimal rounding.")
        final_page = load_page(run_dir / "export" / "corrected.png")
        residual = estimate(final_page, model)
        changes = []
        for added in (-3, -1.5, 1.5, 3):
            view = image.rotate(added, Image.Resampling.BICUBIC, expand=True, fillcolor="white")
            result = estimate(view, model)
            delta = result["source_skew_ccw_deg"] - base if result["source_skew_ccw_deg"] is not None else None
            changes.append({"injected_ccw_deg": added, "source_estimate_deg": result["source_skew_ccw_deg"],
                            "observed_change_deg": None if delta is None else round(delta, 4),
                            "change_error_deg": None if delta is None else round(delta - added, 4),
                            "status": result["status"], "reasons": result["reasons"]})
        evidence = {"kind": "real scan replay", "source_url":
                    "https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.2/skimage/data/page.png",
                    "absolute_ground_truth_deg": None, "review": review, "export": final,
                    "verified_output_hash": digest(run_dir / "export" / "corrected.png") == final["output_sha256"],
                    "reestimated_after_export": residual, "perturbations": changes}
    dump(output, evidence)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("page_png", type=Path, help="scikit-image v0.25.2 skimage/data/page.png")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    run(a.page_png, a.out)
