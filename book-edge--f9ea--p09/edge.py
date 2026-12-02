"""Separate a closed and a fanned artwork into paint for the physical facets."""
import argparse
import json
import math
import os
from pathlib import Path
import tempfile

from PIL import Image
from plates import print_sheets
from proof import read_pack, render

FACE, TIP = 12, 4


def artwork(path):
    with Image.open(path) as im:
        if im.width * im.height > 20_000_000:
            raise ValueError("source exceeds 20 megapixels")
        if im.mode != "RGB":
            raise ValueError(f"{path}: convert artwork to opaque RGB first")
        return im.copy()


def separate(closed, fanned, m, out):
    width, n = m["samples"], m["leaves"]
    # The normal view assigns sin²(fan) of each projected cell to the recto.
    face_fraction = math.sin(math.radians(m["design_fan_deg"])) ** 2
    tip = closed.resize((width, n*TIP), Image.Resampling.BOX)
    face = Image.new("RGB", (width, n*FACE))
    for leaf in range(n):
        lower, upper = leaf * fanned.height / n, (leaf + face_fraction) * fanned.height / n
        # PIL BOX area resampling handles fine and coarse sources; boxes stay in source coordinates.
        rows = fanned.resize((width, FACE), Image.Resampling.BOX,
                             box=(0, lower, fanned.width, upper))
        face.paste(rows, (0, leaf*FACE))
    tip.save(out / "tip.png")
    face.save(out / "face.png")


def make(args):
    limits = [(args.leaves, 2, 512, "leaves"), (args.thickness, 0.05, 1.2, "leaf thickness"),
              (args.fan, 5, 80, "design fan"), (args.length, 20, 235, "edge length")]
    for value, low, high, name in limits:
        if not low <= value <= high:
            raise ValueError(f"{name} must be between {low} and {high}")
    # Ten source samples/mm, close to 254 dpi along the long edge.
    width = round(10 * args.length)
    if width * args.leaves * FACE > 8_000_000:
        raise ValueError("atlas exceeds 8 megapixels; reduce edge length or leaf count")
    out = args.out
    if os.path.lexists(out):
        raise ValueError(f"destination already exists: {out}; choose a new directory")
    closed, fanned = artwork(args.closed), artwork(args.fanned)
    m = dict(format="fore-edge/1", length_mm=args.length, thickness_mm=args.thickness,
             design_fan_deg=args.fan, ledge_mm=args.thickness * math.tan(math.radians(args.fan)),
             leaves=args.leaves, samples=width, face_rows=FACE, tip_rows=TIP,
             axes="x: head to tail; leaf 1 at front; face rows inner to tip; tip rows recto to verso")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        pack = Path(stage) / "pack"
        pack.mkdir()
        (pack / "geometry.json").write_text(json.dumps(m, indent=2)+"\n")
        closed.save(pack / "source-closed.png")
        fanned.save(pack / "source-fanned.png")
        separate(closed, fanned, m, pack)
        for label, angle in [("closed", 0), ("fanned", args.fan)]:
            render(pack, angle).save(pack / f"{label}-proof.png")
        print_sheets(pack)
        pack.rename(out)
    print(f"{out}: {args.leaves} leaves, {m['ledge_mm']:.4f} mm exposed recto; "
          f"{100*math.cos(math.radians(args.fan))**2:.2f}% cut edge in the fanned view")



def calibrate(args):
    m, _ = read_pack(args.pack)
    if not all(math.isfinite(v) for v in (args.block_mm, args.run_mm, args.error_mm)):
        raise ValueError("measurements and error must be finite")
    if not (args.error_mm >= 0 and args.block_mm > args.error_mm and args.run_mm >= args.error_mm):
        raise ValueError("uncertainty must keep thickness positive and fan displacement nonnegative")
    if os.path.lexists(args.out):
        raise ValueError("destination exists; choose a new calibration directory")
    n = m["leaves"]
    scenarios = [("measured", args.block_mm, args.run_mm)]
    for block_sign, block_label in [(-1,"thin"),(1,"thick")]:
        for run_sign, run_label in [(-1,"narrow"),(1,"wide")]:
            scenarios.append((block_label+"-"+run_label, args.block_mm+block_sign*args.error_mm,
                              args.run_mm+run_sign*args.error_mm))
    report = {"measurement": {"block_mm": args.block_mm, "first_to_last_tip_run_mm": args.run_mm,
                              "plus_or_minus_mm_per_reading": args.error_mm},
              "scenarios": [], "assumption": "uniform leaf and ledge; eye normal to measured fan"}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as stage:
        out = Path(stage)/"proofs"
        out.mkdir()
        for name, block, run in scenarios:
            thick, ledge = block/n, run/(n-1)
            angle = math.degrees(math.atan2(ledge,thick))
            image = render(args.pack, angle, measured_thickness=thick)
            image.save(out/f"{name}.png")
            tip_fraction = thick**2 / (thick**2 + ledge**2)
            bare_fraction = (1-tip_fraction)*max(0,ledge-m["ledge_mm"])/ledge if ledge else 0.
            report["scenarios"].append(dict(case=name, thickness_mm=thick, exposed_mm=ledge,
                fan_deg=angle, cut_tip_percent=100*tip_fraction, bare_stock_percent=100*bare_fraction,
                covered_paint_mm=max(0,m["ledge_mm"]-ledge), projected_height_mm=n*math.hypot(thick,ledge)))
        (out/"measurements.json").write_text(json.dumps(report,indent=2)+"\n")
        out.rename(args.out)
    print(f"{args.out}: measured fan {report['scenarios'][0]['fan_deg']:.2f} degrees; "
          "five views include the four measurement-error corners.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    a = sub.add_parser("make", help="generate facet atlases, readback proofs and A4 print guides")
    a.add_argument("closed", type=Path)
    a.add_argument("fanned", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("--leaves", type=int, default=72)
    a.add_argument("--thickness", type=float, default=.22, help="millimetres per leaf")
    a.add_argument("--fan", type=float, default=68, help="staircase tilt from the closed block")
    a.add_argument("--length", type=float, default=78, help="head-to-tail length in mm")
    b = sub.add_parser("proof", help="reconstruct a view using only the exported patch pack")
    b.add_argument("pack", type=Path)
    b.add_argument("out", type=Path)
    b.add_argument("--fan", type=float, required=True)
    b.add_argument("--eye", type=float, help="angle to the cut-edge normal, defaults to fan")
    c = sub.add_parser("calibrate", help="reconstruct five views using a measured block and clamp displacement")
    c.add_argument("pack", type=Path)
    c.add_argument("out", type=Path)
    c.add_argument("--block-mm", type=float, required=True, help="pressed thickness of all leaves")
    c.add_argument("--run-mm", type=float, required=True, help="sideways distance from first tip to last tip")
    c.add_argument("--error-mm", type=float, default=.25, help="independent uncertainty on both readings")
    args = parser.parse_args()
    try:
        if args.mode == "make":
            make(args)
        elif args.mode == "calibrate":
            calibrate(args)
        else:
            if os.path.lexists(args.out):
                raise ValueError("proof output exists; choose a fresh PNG filename")
            render(args.pack, args.fan, args.eye).save(args.out, format="PNG")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"fore-edge: {error}\n")


if __name__ == "__main__":
    main()
