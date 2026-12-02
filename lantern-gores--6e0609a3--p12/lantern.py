#!/usr/bin/env python3
"""Generate a printable, true-size sphere gore master and its tiled edition."""
import argparse
import csv
from dataclasses import asdict
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from geometry import Job, PAPERS, PAD, layouts, measures, outline
from plates import render


def generate(job, dest):
    if dest.exists():
        raise ValueError(f"output already exists: {dest}; choose a new directory")
    shape, art, centre, notches, flaps = outline(job)
    tiles, marks = layouts(job, art)
    metrics = measures(job)
    manifest = {"format": "lantern-gores/1", "units":"mm", "job":asdict(job),
                "page_mm":PAPERS[job.paper], "master_mm":art, "north_tip_mm":[centre,PAD],
                "measurements":metrics, "notch_pairs":notches, "flaps":flaps,
                "tile_translation":"page = master - origin_master_mm + page_frame_mm[:2]",
                "tiles":tiles, "assembly_crosses_master_mm":marks}
    dest.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp)/"result"
        staged.mkdir()
        render(staged,job,shape,art,tiles,marks,metrics)
        (staged/"layout.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
        with (staged/"measurements.csv").open("w",newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["latitude_deg","from_north_mm","finished_width_mm","half_width_mm","edge_meridional_scale"])
            for latitude in range(90,-91,-5):
                distance = job.radius*math.radians(90-latitude)
                width = job.width(distance)
                scale = math.hypot(1,math.pi/job.gores*math.sin(math.radians(latitude)))
                writer.writerow([latitude,f"{distance:.5f}",f"{width:.5f}",f"{width/2:.5f}",f"{scale:.7f}"])
        if dest.exists():
            raise ValueError(f"output already exists: {dest}")
        staged.rename(dest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diameter",type=float,default=300,metavar="MM")
    parser.add_argument("--gores",type=int,default=8)
    parser.add_argument("--tab",type=float,default=6,metavar="MM",help="maximum tab depth, normal to seam")
    parser.add_argument("--paper",choices=PAPERS,default="A4")
    parser.add_argument("--margin",type=float,default=12,metavar="MM")
    parser.add_argument("--overlap",type=float,default=12,metavar="MM")
    parser.add_argument("--out",type=Path,required=True,help="a new directory for the complete pattern")
    args = vars(parser.parse_args())
    dest = args.pop("out")
    try:
        manifest = generate(Job(**args),dest)
    except (ValueError,OSError) as exc:
        parser.exit(2,f"lantern: {exc}\n")
    print(f"{dest}/pattern.pdf | {len(manifest['tiles'])} tile(s) + assembly map | trace {args['gores']} pieces")


if __name__ == "__main__":
    main()
