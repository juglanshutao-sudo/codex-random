#!/usr/bin/env python3
"""Generate a reproducible print plate, a strand atlas and auditable crossing orders."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from engraving import Engraving, edition, ink_edition, study
from knot import BORDERS, FIELDS, Diagram, seeded_tiles, validate_tiles

SCHEMA = "knot-reliquary/1"


def compact(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",",":"))


def check_recipe(recipe):
    if not isinstance(recipe, dict) or recipe.get("schema") != SCHEMA:
        raise ValueError(f"recipe schema must be {SCHEMA}")
    for key in ("seed","tiles","border","field"):
        if key not in recipe:
            raise ValueError(f"missing recipe key: {key}")
    if not isinstance(recipe["seed"], str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", recipe["seed"]):
        raise ValueError("seed must be 1–32 letters, digits, dots, hyphens or underscores")
    if recipe["border"] not in tuple(BORDERS) or recipe["field"] not in (*FIELDS, "custom"):
        raise ValueError("unrecognized field or border in recipe")
    validate_tiles(recipe["tiles"])
    return {key: recipe[key] for key in ("schema","seed","field","tiles","border")}


def write_data(folder, d, recipe, idcode):
    def save_json(name, data):
        (folder/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    save_json("recipe.json",recipe)
    report = {
        "edition":idcode, "rings":d.rows, "sectors":d.cols, "strands":len(d.loops),
        "crossings":len(d.crossings), "ports_traced":sum(2*len(w) for w in d.loops),
        "ports_expected":4*d.rows*d.cols, "visits":sum(map(len,d.words)),
        "components":[{
            "strand":i+1, "tile_passages":len(loop), "first_port":{
                "ring":loop[0].row+1, "sector":loop[0].col+1, "port":"NESW"[loop[0].enter]},
            "cyclic_visits":word
        } for i,(loop,word) in enumerate(zip(d.loops,d.words))],
    }
    save_json("structure.json",report)
    with (folder/"crossings.csv").open("w",encoding="utf-8",newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["strand","visit","crossing","pass","ring","sector","enter","leave"])
        for i,(loop,word) in enumerate(zip(d.loops,d.words),1):
            for j,(s,v) in enumerate(zip((s for s in loop if s.crossing),word),1):
                writer.writerow([i,j,abs(v),"over" if v>0 else "under",
                                 s.row+1,s.col+1,"NESW"[s.enter],"NESW"[s.leave]])


def pdf_bundle(folder, sheets):
    if not shutil.which("inkscape") or not shutil.which("pdfunite"):
        raise ValueError("PDF export requires Inkscape and Poppler pdfunite; omit --pdf for SVG output")
    with tempfile.TemporaryDirectory(prefix="pdf-",dir=folder) as temp:
        directory = Path(temp)
        env = dict(os.environ, SOURCE_DATE_EPOCH="946684800", INKSCAPE_PROFILE_DIR=str(directory/"profile"))
        pdfs = []
        for item in [*sheets,folder/"plate-ink.svg"]:
            target = directory/(item.stem+".pdf")
            subprocess.run(["inkscape",str(item),"--export-text-to-path",f"--export-filename={target}"],
                           check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env)
            if item.name == "plate-ink.svg":
                target.replace(folder/"plate-ink.pdf")
            else:
                pdfs.append(str(target))
        subprocess.run(["pdfunite",*pdfs,str(folder/"folio.pdf")],check=True,stderr=subprocess.PIPE)


def export(recipe, output, pdf):
    recipe = check_recipe(recipe)
    output = output.absolute()
    if output.exists() or output.is_symlink():
        raise ValueError(f"output already exists: {output}; select a new folder")
    output.parent.mkdir(parents=True,exist_ok=True)
    d = Diagram(recipe["tiles"],recipe["border"])
    art = Engraving(d)
    idcode = hashlib.sha256(compact(recipe).encode()).hexdigest()[:8].upper()
    # Reserve the destination atomically. Construct in a sibling and publish files together.
    output.mkdir()
    try:
        with tempfile.TemporaryDirectory(prefix=".reliquary-",dir=output.parent) as staging:
            folder = Path(staging)/"edition"
            folder.mkdir()
            write_data(folder,d,recipe,idcode)
            title = folder/"plate.svg"
            title.write_text(edition(art,recipe["seed"],idcode),encoding="utf-8")
            (folder/"plate-ink.svg").write_text(ink_edition(art,recipe["seed"],idcode),encoding="utf-8")
            sheets = [title]
            for i,word in enumerate(d.words):
                for j in range(max(1,math.ceil(len(word)/90))):
                    p = folder/f"strand-{i+1:02d}-{j+1:02d}.svg"
                    p.write_text(study(art,recipe["seed"],idcode,i,j),encoding="utf-8")
                    sheets.append(p)
            if pdf:
                pdf_bundle(folder,sheets)
            os.replace(folder,output)
    except BaseException:
        if output.is_dir() and not any(output.iterdir()):
            output.rmdir()
        raise
    print(f"{idcode} | {len(d.loops)} closed strands | {len(d.crossings)} crossings | "
          f"{len(sheets)} bound sheets + 1 ink proof | {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action",required=True)
    make = actions.add_parser("make",help="compose a new edition")
    make.add_argument("--seed",default="orchid")
    make.add_argument("--rings",type=int,choices=range(1,7),default=3)
    make.add_argument("--sectors",type=int,choices=range(6,33,2),default=20)
    make.add_argument("--border",choices=BORDERS,default="counter")
    make.add_argument("--field",choices=FIELDS,default="rosette")
    make.add_argument("--tiles",type=Path,help="custom X/L/R rows; overrides field, rings and sectors")
    replay = actions.add_parser("replay",help="regenerate all sheets using an exported recipe")
    replay.add_argument("recipe",type=Path)
    for cmd in (make,replay):
        cmd.add_argument("--out",type=Path,required=True,help="new output directory")
        cmd.add_argument("--pdf",action="store_true",help="also bind the sheets into an A4 vector PDF")
    args = parser.parse_args()
    try:
        if args.action == "replay":
            recipe = json.loads(args.recipe.read_text(encoding="utf-8"))
        else:
            tiles = (args.tiles.read_text(encoding="utf-8").splitlines() if args.tiles else
                     seeded_tiles(args.seed,args.rings,args.sectors,args.field))
            recipe = {"schema":SCHEMA,"seed":args.seed,"tiles":tiles,"border":args.border,
                      "field":"custom" if args.tiles else args.field}
        export(recipe,args.out,args.pdf)
    except subprocess.CalledProcessError as err:
        parser.exit(1,f"PDF export failed: {err.stderr.decode(errors='replace')}\n")
    except (ValueError,OSError) as err:
        parser.exit(2,f"press: {err}\n")


if __name__ == "__main__":
    main()
