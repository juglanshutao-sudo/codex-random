#!/usr/bin/env python3
"""Generate the complete original-art workflow and PNG comparison plate."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from sample_art import BRAND_GOLD, write_samples


ROOT = Path(__file__).resolve().parent
PALETTE = ROOT / "palette.py"
INK, PAPER, SECONDARY, RULE, ACCENT = "#1B2630", "#F3EADF", "#49525C", "#C9B9AA", "#A74432"


def run(*args):
    subprocess.run([sys.executable, str(PALETTE), *map(str, args)], check=True)


@lru_cache(maxsize=32)
def font(size, face):
    faces = {
        "serif": ("LiberationSerif-Regular.ttf", "/usr/share/fonts/truetype/liberation2/"),
        "bold": ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/"),
        "mono": ("DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/"),
        "sans": ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/"),
    }
    name, directory = faces[face]
    for candidate in [name, directory + name]:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def draw_plate(directory):
    art = directory / "art"
    model = json.loads((directory / "models" / "refitted.json").read_text())
    canvas = Image.new("RGB", (1304, 852), PAPER)
    pen = ImageDraw.Draw(canvas)

    def line(x, y, string, size=18, face="sans", fill=INK):
        pen.text((x, y), string, font=font(size, face), fill=fill, anchor="lt")

    def artwork(path, x, y, width):
        with Image.open(path) as original:
            size = (width, original.height * width // original.width)
            canvas.paste(original.convert("RGB").resize(size, Image.Resampling.NEAREST), (x, y))

    pen.rectangle((0, 0, 1303, 10), fill=INK)
    line(32, 31, "EMBER COAST   /   COLOUR STUDIES", 15, "bold", ACCENT)
    line(30, 56, "Palette Apprentice", 53, "serif")
    line(34, 119, "A fitted colour study for a coastal pixel-art series.", 19, "sans", SECONDARY)

    artwork(art / "ember-observatory.png", 34, 162, 235)
    line(287, 167, "TRAINING REFERENCE", 14, "bold", ACCENT)
    line(286, 191, "Ember Observatory", 28, "serif")
    line(287, 231, "The lamp gold and deep ink survive the refit.", 17, "sans", SECONDARY)
    line(287, 257, "Lock flags and RGB values travel in the JSON model.", 17, "sans", SECONDARY)

    line(752, 167, "REFITTED CODEBOOK  /  8 COLOURS", 14, "bold", ACCENT)
    for n, swatch in enumerate(model["swatches"]):
        x = 751 + 64 * n
        color = tuple(swatch["rgb"])
        pen.rectangle((x, 193, x + 60, 240), fill=color)
        line(x + 1, 250, "{:02X}{:02X}{:02X}".format(*color), 13, "mono")
        if swatch["locked"]:
            line(x + 1, 270, "LOCK", 12, "bold", ACCENT)
    pen.line((34, 317, 1270, 317), fill=RULE, width=2)

    columns = [
        ("Target original", None), ("Reference transfer", "transfer"),
        ("Fixed RGB grid", "fixed_rgb_grid"), ("Target median cut", "pillow_median_cut"),
    ]
    rows = [
        ("Wharflight", "RELATED TARGET", "wharflight.png", "related"),
        ("Glass Reef", "DISTANT TARGET", "glass-reef.png", "distant"),
    ]
    for row, (name, context, image, folder) in enumerate(rows):
        y = 330 + row * 242
        report = json.loads((directory / folder / "report.json").read_text())["results"]
        line(34, y, name, 25, "serif")
        line(184, y + 5, context, 13, "bold", ACCENT)
        for column, (title, method) in enumerate(columns):
            x = 34 + 311 * column
            path = art / image if method is None else directory / folder / report[method]["file"]
            artwork(path, x, y + 32, 301)
            if method is not None:
                result = report[method]
                line(x, y + 213, f"{title}   ·   ΔE {result['delta_e76_mean']:.2f}", 16, "bold")
            else:
                line(x, y + 213, title, 16, "bold")
    pen.line((34, 821, 1270, 821), fill=RULE, width=1)
    line(34, 833, "ΔE = mean CIELAB ΔE76 · lower is closer to the target · every output uses an 8-colour budget.",
         13, "sans", SECONDARY)
    canvas.save(directory / "comparison-plate.png")


def workflow(out):
    art = out / "art"
    models = out / "models"
    models.mkdir(parents=True, exist_ok=True)
    write_samples(art)
    original = art / "ember-observatory.png"
    initial = models / "initial.json"
    edited = models / "edited.json"
    refitted = models / "refitted.json"
    run("train", original, "-k", 8, "--seed", 16, "--lock", BRAND_GOLD, "-o", initial)
    run("inspect", initial)
    run("edit", initial, "--set", "2:#101826", "--lock-slot", 2, "-o", edited)
    run("refit", original, edited, "-o", refitted)
    run("apply", refitted, art / "wharflight.png", "-o", out / "reopened.png")
    run("compare", refitted, art / "wharflight.png", "-o", out / "related")
    run("compare", refitted, art / "glass-reef.png", "-o", out / "distant")
    draw_plate(out)
    print(f"Comparison plate → {out / 'comparison-plate.png'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("demo-output"))
    workflow(parser.parse_args().output)
