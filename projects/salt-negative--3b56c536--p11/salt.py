"""Offline command line for Salt Negative."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zlib

from growth import MASKS, grow
import history
import replay_reader
from printmaker import SCORES, engraving, replay_sheet, single, triptych


def bounded(low, high):
    def parse(s):
        n = int(s)
        if not low <= n <= high:
            raise argparse.ArgumentTypeError(f"expected {low} to {high}")
        return n
    return parse


def raster(vector, width, env):
    from PIL import Image
    dest = vector.with_suffix(".png")
    args = ["inkscape",str(vector),f"--export-filename={dest}",f"--export-width={width}"]
    p = subprocess.run(args,capture_output=True,env=env)
    if p.returncode or not dest.is_file():
        raise RuntimeError(f"Inkscape failed for {vector.name}: {p.stderr.decode(errors='replace')[-500:]}")
    # Remove renderer metadata and specify the intended print resolution.
    with Image.open(dest) as im:
        pixel_data=im.convert("RGB")
    pixel_data.save(dest,format="PNG",dpi=(300,300),compress_level=9)


def run(args, dest, work):
    env = os.environ.copy()
    for key, folder in (("XDG_CACHE_HOME","cache"),("XDG_CONFIG_HOME","config")):
        env[key] = str(work/folder)
        Path(env[key]).mkdir()
    def output(stem, artwork, width):
        vector = dest/(stem+".svg")
        vector.write_text(artwork,encoding="utf-8")
        if not args.vector_only:
            raster(vector,width,env)
    if args.action == "replay":
        r = history.read(args.record)
        score = args.score or r.get("score","evaporite")
        output("replay",replay_sheet(r,score),1920)
        (dest/"reader.html").write_text(replay_reader.render([r],score),encoding="utf-8")
        ending = " · launch budget exhausted" if r["status"] == "partial" else ""
        print(f'Replayed {r["status"].upper()} record: {len(r["events"])}/{r["target"]} deposits{ending}')
        return 0
    budget = args.budget if args.budget is not None else min(100000,args.particles*40)
    records=[]
    pictures=[]
    for i,mask in enumerate(args.masks):
        r = grow(args.edition,mask,args.particles,budget,record_launches=True)
        r["score"] = args.score
        prefix = f'{i+1:02d}-{mask}'
        history.write(dest/(prefix+".json.gz"),r)
        pic = engraving(r,SCORES[args.score])
        records.append(r)
        pictures.append(pic)
        output(prefix,single(i,r,pic,args.score),1140)
        print(f'{prefix}  {len(r["events"])}/{r["target"]} deposits  {r["attempts"]} attempts  {r["status"]}')
    output("triptych",triptych(records,pictures,args.score),2646)
    output("replay",replay_sheet(records[0],args.score),1920)
    (dest/"reader.html").write_text(replay_reader.render(records,args.score),encoding="utf-8")
    digests = {p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(dest.iterdir())}
    metadata = {"edition":args.edition,"masks":args.masks,"score":args.score,
                "particles":args.particles,"budget_per_plate":budget,
                "status":[r["status"] for r in records], "sha256":digests}
    (dest/"manifest.json").write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf-8")
    if any(r["status"] == "partial" for r in records):
        print("Attempt budget exhausted. The partial prints and histories have been saved.",file=sys.stderr)
        return 2
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Grow and print a seeded folio, or replay its archived history.")
    sub = parser.add_subparsers(dest="action",required=True)
    make = sub.add_parser("grow",help="render three plates from one edition seed")
    make.add_argument("--edition",type=bounded(0,2147483647),default=73)
    make.add_argument("--particles",type=bounded(1,6000),default=840)
    make.add_argument("--budget",type=bounded(0,100000),help="maximum launches per plate (default: 40 × particles, capped at 100000)")
    make.add_argument("--masks",nargs=3,choices=MASKS,default=list(MASKS))
    replay = sub.add_parser("replay",help="export the interactive event reader and five-stage print of an archived plate")
    replay.add_argument("record",type=Path)
    for command in (make,replay):
        command.add_argument("--score",choices=SCORES,default="evaporite" if command is make else None)
        command.add_argument("--out",required=True,type=Path,help="new or empty output directory")
        command.add_argument("--vector-only",action="store_true",help="SVG and records only (standard Python)")
    args = parser.parse_args(argv)
    out = args.out.absolute()
    try:
        if out.exists() and (not out.is_dir() or any(out.iterdir())):
            raise ValueError(f"choose a new or empty directory: {out}")
        out.parent.mkdir(parents=True,exist_ok=True)
        if not args.vector_only and not shutil.which("inkscape"):
            raise ValueError("Inkscape is needed for PNG output; use --vector-only for SVG")
        with tempfile.TemporaryDirectory(dir=out.parent,prefix=".salt-") as scratch:
            stage=Path(scratch)/"folio"
            stage.mkdir()
            result=run(args,stage,Path(scratch))
            os.replace(stage,out)
        return result
    except (OSError,ValueError,TypeError,ImportError,RuntimeError,EOFError,zlib.error) as err:
        print(f"Salt Negative: {err}",file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
