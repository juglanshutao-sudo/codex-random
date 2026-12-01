"""Pull a numbered digital mezzotint edition of The Ebb Shell."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from plate import Plate


REGIONS = ("sky", "shoal", "shell")
PAPER = "#f3efe3"
INK = "#292a27"
RUST = "#90462e"


def letter(size, family="sans"):
    names = {"serif": "DejaVuSerif.ttf", "sans": "DejaVuSans.ttf",
             "mono": "DejaVuSansMono.ttf"}
    try:
        return ImageFont.truetype(names[family], size)
    except OSError:
        return ImageFont.load_default(size=size)


def sheet(folder, rows, seed):
    cols = 2 if len(rows) in (2, 4) else 3
    thumb_w, thumb_h = 320, 221
    gap, margin, top = 24, 46, 125
    col_w, row_h = thumb_w + gap, thumb_h + 64
    width = margin * 2 + cols * col_w - gap
    height = top + math.ceil(len(rows)/cols)*row_h + 10
    page = Image.new("RGB", (width, height), PAPER)
    pen = ImageDraw.Draw(page)
    pen.text((margin, 33), "The Ebb Shell", font=letter(42, "serif"), fill=INK)
    pen.text((width - margin, 50), f"MEZZOTINT  /  SEED {seed}", anchor="ra",
             font=letter(14, "mono"), fill=RUST)
    pen.line((margin, 96, width - margin, 96), fill=INK)
    for i, row in enumerate(rows):
        col, line = i % cols, i // cols
        x, y = margin + col*col_w, top + line*row_h
        with Image.open(folder / row["file"]) as source:
            thumb = source.copy()
        thumb.thumbnail((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        px, py = x + (thumb_w - thumb.width)//2, y + (thumb_h - thumb.height)//2
        page.paste(thumb.convert("RGB"), (px, py))
        pen.text((x, y + thumb_h + 10), f"{i + 1:02}  {row['label']}",
                 font=letter(15, "serif"), fill=INK)
        pen.text((x + thumb_w, y + thumb_h + 12), f"{row['exposure']:.2f}",
                 anchor="ra", font=letter(13, "mono"), fill=RUST)
    page.save(folder / "contact-sheet.png")


def printed_page(pdf, file, row, seed, total):
    page_w, page_h = landscape(A4)
    with Image.open(file) as im:
        width, height = im.size
    factor = min((page_w - 116) / width, (page_h - 126) / height)
    w, h = width * factor, height * factor
    x, y = (page_w - w)/2, 74 + (page_h - 126 - h)/2
    pdf.setFillColor(PAPER)
    pdf.rect(0, 0, page_w, page_h, fill=1, stroke=0)
    with file.open("rb") as source:
        pdf.drawImage(ImageReader(source), x, y, w, h)
    pdf.setFillColor(INK)
    pdf.setFont("Times-Italic", 17)
    pdf.drawString(58, 40, "The Ebb Shell")
    pdf.setFont("Times-Roman", 14)
    pdf.drawCentredString(page_w / 2, 42, row["label"])
    pdf.setFillColor(RUST)
    pdf.setFont("Courier", 11)
    pdf.drawRightString(page_w - 58, 42, f"{seed}  /  {row['state']:02} OF {total:02}")
    pdf.showPage()


def pull(folder, width, height, seed, exposure, steps, gains):
    plate = Plate(width, height, seed, gains)
    pdf = canvas.Canvas(str(folder / "edition.pdf"), pagesize=landscape(A4),
                        pageCompression=1, invariant=1)
    pdf.setTitle("The Ebb Shell")
    pdf.setAuthor("Mezzotint Field")
    rows = []
    for i, current in enumerate(np.linspace(0., exposure, steps)):
        tone, lifted = plate.impression(current)
        file = folder / f"state-{i+1:02}.png"
        Image.fromarray(tone).save(file, dpi=(300, 300))
        if i == 0:
            label = "Rocked ground"
        elif i == steps - 1:
            label = "Final impression"
        else:
            newly_lifted = lifted - rows[-1]["fully_lifted"]
            label = f"Scrape {i:02} / +{newly_lifted:,} cleared"
        row = dict(state=i+1, label=label, exposure=float(current), file=file.name,
                   fully_lifted=lifted, mean_luminance=round(float(tone.mean()), 6),
                   sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        printed_page(pdf, file, row, seed, steps)
        rows.append(row)
    pdf.save()
    sheet(folder, rows, seed)
    manifest = dict(title="The Ebb Shell", width=width, height=height, seed=seed,
                    exposure=exposure, steps=steps, region_gains=dict(zip(REGIONS, gains)),
                    exclusion_radius_px=plate.radius, burrs=plate.tooth_count, states=rows)
    (folder / "edition.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                         encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for all proofs and print folio")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=660)
    parser.add_argument("--seed", type=int, default=619)
    parser.add_argument("--steps", type=int, default=6, help="number of impressions, including ground")
    parser.add_argument("--exposure", type=float, default=1., help="final scrape strength, 0 to 1.5")
    parser.add_argument("--region", action="append", default=[], metavar="NAME=GAIN",
                        help="set sky, shoal or shell gain in [0, 2], repeat for different regions")
    args = parser.parse_args()
    if not (192 <= args.width <= 2000 and 192 <= args.height <= 2000
            and args.width * args.height <= 2400000):
        parser.error("use dimensions from 192 to 2000 px and at most 2,400,000 pixels")
    if not (0 <= args.seed < 2**32 and 2 <= args.steps <= 12 and 0 <= args.exposure <= 1.5):
        parser.error("use a uint32 seed, 2 to 12 states and final exposure from 0 to 1.5")
    gains = dict.fromkeys(REGIONS, 1.)
    for override in args.region:
        try:
            name, value = override.split("=")
            gain = float(value)
            if name not in REGIONS or not 0 <= gain <= 2:
                raise ValueError
        except ValueError:
            parser.error(f"invalid region {override!r}; use sky, shoal or shell and a gain from 0 to 2")
        gains[name] = gain
    if args.output.exists() or args.output.is_symlink():
        parser.error("output must be a new directory")
    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".mezzotint-", dir=args.output.parent) as temp:
            edition = Path(temp) / "edition"
            edition.mkdir()
            manifest = pull(edition, args.width, args.height, args.seed, args.exposure,
                            args.steps, list(gains.values()))
            edition.rename(args.output)
    except OSError as exc:
        parser.exit(1, f"cannot export edition: {exc}\n")
    print(f"{manifest['steps']} registered impressions, {manifest['burrs']} burrs → {args.output}")


if __name__ == "__main__":
    main()
