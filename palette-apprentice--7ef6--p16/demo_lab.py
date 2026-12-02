#!/usr/bin/env python3
"""Compare persisted RGB and CIELAB fits on the same locked-palette workflow."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from demo import ACCENT, INK, PAPER, RULE, SECONDARY, font, run
from engine import rgb_to_lab


BETTER = "#1B807C"
WORSE = "#AB4932"
NEUTRAL = (240, 231, 217)
SCALE = 8.0


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rgb_data(path):
    with Image.open(path) as original:
        return np.asarray(original.convert("RGB"))


def delta_overlay(original, rgb_mapped, lab_mapped):
    """Lab residual minus RGB residual, both measured in ordinary ΔE76."""
    root = rgb_to_lab(rgb_data(original))
    rgb_error = np.linalg.norm(root - rgb_to_lab(rgb_data(rgb_mapped)), axis=-1)
    lab_error = np.linalg.norm(root - rgb_to_lab(rgb_data(lab_mapped)), axis=-1)
    change = lab_error - rgb_error
    tiled = np.empty((*change.shape, 3), dtype=np.uint8)
    for mask, paint in [(change <= 0, BETTER), (change > 0, WORSE)]:
        gain = np.minimum(np.abs(change[mask]) / SCALE, 1)[:, None]
        pigment = np.array([int(paint[i:i + 2], 16) for i in [1, 3, 5]])
        tiled[mask] = np.rint((1 - gain) * NEUTRAL + gain * pigment).astype(np.uint8)
    summary = {
        "lab_closer_pixels": int((change < -1e-9).sum()),
        "lab_farther_pixels": int((change > 1e-9).sum()),
        "unchanged_pixels": int((np.abs(change) <= 1e-9).sum()),
        "heatmap_scale_delta_e76": [-SCALE, SCALE],
    }
    return Image.fromarray(tiled), summary


def draw_plate(fixtures, directory, rgb_model, lab_model, comparisons):
    canvas = Image.new("RGB", (1304, 856), PAPER)
    pen = ImageDraw.Draw(canvas)

    def caption(x, y, value, size, face="sans", fill=INK):
        pen.text((x, y), value, fill=fill, font=font(size, face), anchor="lt")

    def art(path, x, y, width):
        with Image.open(path) as original:
            size = (width, original.height * width // original.width)
            canvas.paste(original.convert("RGB").resize(size, Image.Resampling.NEAREST), (x, y))

    pen.rectangle((0, 0, 1303, 10), fill=INK)
    caption(33, 31, "EMBER COAST   /   DISTANCE STUDY", 15, "bold", ACCENT)
    caption(32, 58, "Two distances, two palettes", 51, "serif")
    caption(34, 119, "Held-out transfer from one reference at eight colours, with the same two locks.",
            19, fill=SECONDARY)

    art(fixtures / "art/ember-observatory.png", 34, 158, 192)
    caption(34, 282, "Ember Observatory  /  training", 13, "bold")
    for key, model, xname in [("RGB8 CENTRES", rgb_model, 253), ("CIELAB SOURCE MEDOIDS", lab_model, 764)]:
        caption(xname, 160, key, 15, "bold", ACCENT)
        for index, entry in enumerate(model["swatches"]):
            x = xname + 63 * index
            rgb = tuple(entry["rgb"])
            pen.rectangle((x, 184, x + 58, 227), fill=rgb)
            caption(x, 238, "{:02X}{:02X}{:02X}".format(*rgb), 13, "mono")
            if entry["locked"]:
                caption(x, 258, "LOCK", 12, "bold", ACCENT)
    pen.line((34, 311, 1270, 311), fill=RULE, width=2)

    for index, item in enumerate(comparisons):
        y = 326 + index * 249
        caption(34, y, item["title"], 26, "serif")
        columns = [
            (item["original"], "Target original"),
            (item["rgb_path"], f"RGB fit  ·  ΔE {item['rgb']['delta_e76_mean']:.2f}"),
            (item["lab_path"], f"Lab fit  ·  ΔE {item['lab']['delta_e76_mean']:.2f}"),
            (item["heatmap"], "Local ΔE change"),
        ]
        for i, (path, heading) in enumerate(columns):
            x = 34 + 311 * i
            art(path, x, y + 37, 301)
            caption(x, y + 217, heading, 16, "bold")

    pen.line((34, 825, 1270, 825), fill=RULE, width=1)
    for x, color, label in [(34, BETTER, "Lab closer"), (165, WORSE, "Lab farther")]:
        pen.rectangle((x, 835, x + 17, 849), fill=color)
        caption(x + 24, 835, label, 14, "bold")
    caption(320, 835, "The heatmap colour scale caps at ±8 ΔE76. Headline ΔE is the full-image mean.",
            14, fill=SECONDARY)
    canvas.save(directory / "distance-plate.png")


def workflow(fixtures, directory):
    directory.mkdir(parents=True, exist_ok=True)
    rgb_path = fixtures / "models/refitted.json"
    lab_path = directory / "model.json"
    run("refit", fixtures / "art/ember-observatory.png", rgb_path, "--distance", "lab", "-o", lab_path)
    rgb_model, lab_model = read(rgb_path), read(lab_path)
    comparisons, summary = [], {}
    cases = [
        ("related", "Wharflight", "wharflight.png"),
        ("distant", "Glass Reef", "glass-reef.png"),
    ]
    for folder, title, filename in cases:
        original = fixtures / "art" / filename
        current = directory / folder
        run("compare", lab_path, original, "-o", current)
        rgb_render = fixtures / folder / "transfer.png"
        lab_render = current / "transfer.png"
        rgb_report = read(fixtures / folder / "report.json")["results"]["transfer"]
        lab_report = read(current / "report.json")["results"]["transfer"]
        heatmap, pixels = delta_overlay(original, rgb_render, lab_render)
        heat_path = current / "delta-change.png"
        heatmap.save(heat_path)
        comparisons.append({
            "title": title, "original": original, "rgb_path": rgb_render, "lab_path": lab_render,
            "heatmap": heat_path, "rgb": rgb_report, "lab": lab_report,
        })
        summary[folder] = {"rgb": rgb_report, "lab": lab_report, **pixels}
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    draw_plate(fixtures, directory, rgb_model, lab_model, comparisons)
    print(f"Distance plate → {directory / 'distance-plate.png'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=Path("examples"))
    parser.add_argument("--output", type=Path, default=Path("lab-demo-output"))
    args = parser.parse_args()
    workflow(args.fixtures, args.output)
