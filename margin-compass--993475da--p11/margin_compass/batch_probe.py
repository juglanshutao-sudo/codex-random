"""Replay an operator's interrupted queue using the pinned scikit-image reference scan."""
import argparse
import csv
from pathlib import Path
import shutil
import tempfile
from time import perf_counter

from PIL import Image

from .batch import prepare, read, release
from .estimate import MODEL, digest, load_page
from .research import dump


def replace_choices(csv_path, changes):
    with csv_path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    for row in rows:
        row.update(changes.get(row["id"], {}))
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def replay(real_scan, out):
    if digest(real_scan) != "341a6f0a61557662b02734a9b6e56ec33a915b2c41886b97509dedf2a43b47a3":
        raise ValueError("Provide the original scikit-image 0.25.2 page.png")
    sample = MODEL.parent.parent / "example" / "press-sheet.jpg"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        press = root / "press-sheet.jpg"
        split = root / "split-direction.png"
        blank = root / "blank.png"
        shutil.copyfile(sample, press)
        im = load_page(sample)
        other = im.rotate(-6.4, Image.Resampling.BICUBIC, fillcolor="white")
        im.paste(other.crop((0, 500, im.width, im.height)), (0, 500))
        im.save(split)
        Image.new("L", (350, 220), 255).save(blank)
        q, dest = root / "queue", root / "released"
        start = perf_counter()
        prepare([real_scan, press, split, blank], q)
        intake_seconds = perf_counter() - start
        choices = q / "decisions.csv"
        replace_choices(choices, {
            "p0001": {"action": "accept", "reviewer": "replay"},
            "p0002": {"action": "override", "source_angle": "3.2", "reviewer": "replay",
                      "note": "Known synthetic rotation."},
            "p0003": {"action": "accept", "reviewer": "replay"},
        })
        # Simulate replacing one source while a different reviewed page is released.
        shutil.copyfile(blank, press)
        first = release(q, dest)
        assert [r["result"] for r in first["pages"]] == ["exported", "error", "error", "pending"]
        shutil.copyfile(sample, press)
        replace_choices(choices, {
            "p0003": {"action": "skip", "reviewer": "replay", "note": "Two baseline directions."},
            "p0004": {"action": "override", "source_angle": "0", "reviewer": "replay",
                      "note": "Intentional separator page."},
        })
        start = perf_counter()
        second = release(q, dest)
        retry_seconds = perf_counter() - start
        assert [r["result"] for r in second["pages"]] == ["already_final", "exported", "skipped", "exported"]
        third = release(q, dest)
        assert all(r["result"] == "already_final" for r in third["pages"])
        results = []
        for folder in sorted((q / "reviews").iterdir()):
            review = read(folder / "review.json")
            output = dest / folder.name
            record = read(output / ("skip.json" if (output / "skip.json").exists() else "provenance.json"))
            checked = None
            if (output / "corrected.png").exists():
                with Image.open(output / "corrected.png") as saved:
                    saved.load()
                    checked = list(saved.size)
                assert digest(output / "corrected.png") == record["output_sha256"]
            results.append({"id": folder.name, "review": review, "final": record, "readback_size": checked})
        dump(out, {"model_sha256": digest(MODEL), "decision_maker": "scripted workflow replay",
                   "intake_seconds": round(intake_seconds, 3), "retry_seconds": round(retry_seconds, 3),
                   "first_release": first, "after_restoring_source_and_reviewing": second,
                   "unchanged_retry": third, "evidence": results})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("page_png", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    replay(a.page_png, a.out)
