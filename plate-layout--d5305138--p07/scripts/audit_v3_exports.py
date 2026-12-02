"""Hash every V3 bundle; render all representative PDF pages and SVG sources."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from plate_layout.verify import verify_plan


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--run-label",default="refinement"); args=parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}",args.run_label): raise SystemExit("Invalid run label")
    suffix="v3-"+args.run_label; evidence=ROOT/"evidence"/suffix; bundles=ROOT/"examples"/suffix
    target=evidence/"export-visual-audit.json"
    if target.exists(): raise SystemExit("Preserve existing visual audit and choose a fresh run label.")
    for executable in ("pdftoppm","pdfinfo","pdftotext","inkscape"):
        if not shutil.which(executable): raise SystemExit("Missing visual audit dependency: "+executable)
    commands=[]
    def run(argv):
        r=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True)
        commands.append({"argv":list(map(str,argv)),"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
        if r.returncode: raise RuntimeError(r.stderr)
        return r.stdout
    # Six candidates exercise the fully occupied search-accounting table.
    print_folder=bundles/"print-original-96"
    run([sys.executable,"-m","plate_layout","export",str(bundles/"output-original-96/plan.json"),"--out",str(print_folder),"--formats","csv,svg,pdf"])
    hashes=[]; renders=[]
    for folder in sorted(p for p in bundles.iterdir() if p.is_dir() and (p/"exports.json").exists()):
        plan=json.loads((folder/"plan.json").read_text()); validation=verify_plan(plan,folder/"wells.csv")
        if not validation["valid"]: raise RuntimeError(validation["errors"])
        manifest=json.loads((folder/"exports.json").read_text()); checks=[]
        for entry in manifest["files"]:
            path=folder/entry["name"]; digest=hashlib.sha256(path.read_bytes()).hexdigest()
            if digest!=entry["sha256"]: raise RuntimeError("Bundle hash mismatch: "+str(path))
            if path.suffix==".svg" and ET.parse(path).getroot().tag!="{http://www.w3.org/2000/svg}svg": raise RuntimeError("Invalid SVG root")
            checks.append({"file":path.name,"sha256":digest,"svg_parsed":path.suffix==".svg"})
        hashes.append({"bundle":str(folder.relative_to(ROOT)),"plan_sha256":plan["plan_sha256"],"independently_valid":True,"files":checks})
        pdf=folder/"plate-atlas.pdf"
        if not pdf.exists(): continue
        case=folder.name.removeprefix("output-"); info=run(["pdfinfo",str(pdf)])
        pages=int(re.search(r"^Pages:\s+(\d+)",info,re.M).group(1))
        render_dir=ROOT/"tmp"/suffix/("render-"+case); render_dir.mkdir(parents=True,exist_ok=True)
        run(["pdftoppm","-png","-scale-to","1190",str(pdf),str(render_dir/"page")])
        images=sorted(render_dir.glob("page-*.png"),key=lambda p:int(p.stem.split("-")[-1]))
        if len(images)!=pages: raise RuntimeError("PDF render count mismatch")
        shutil.copyfile(images[0],evidence/f"preview-{case}.png")
        if case=="strict-384": shutil.copyfile(images[1],evidence/"preview-strict-384-detail.png")
        feasibility_index=len(list(folder.glob("plate-detail-*.svg")))+2
        shutil.copyfile(images[feasibility_index],evidence/f"preview-{case}-feasibility.png")
        contacts=[]
        for batch in range(math.ceil(pages/8)):
            subset=images[batch*8:(batch+1)*8]
            sheet=Image.new("RGB",(1230,math.ceil(len(subset)/2)*451),"#e4ebed"); draw=ImageDraw.Draw(sheet)
            for i,path in enumerate(subset):
                with Image.open(path) as im:
                    thumb=im.convert("RGB"); thumb.thumbnail((595,421),Image.Resampling.LANCZOS)
                    x,y=(i%2)*615+10,(i//2)*451+20
                    sheet.paste(thumb,(x,y)); draw.text((x,y-15),f"{case} / page {batch*8+i+1}",fill="#192e37")
            name=f"preview-{case}-contact-{batch+1}.png"; sheet.save(evidence/name); contacts.append(str((evidence/name).relative_to(ROOT)))
        svg_previews=[]
        for filename in ("plate.svg","feasibility.svg"):
            path=folder/filename; output=evidence/f"preview-{case}-{path.stem}-svg.png"
            run(["inkscape",str(path),"--export-type=png","--export-width=1190",f"--export-filename={output}"])
            svg_previews.append(str(output.relative_to(ROOT)))
        text=run(["pdftotext","-layout",str(pdf),"-"])
        phrases=["FEASIBILITY SEARCH","support-bitsets-v2","FINAL VALID","WORK MODEL"]
        if not all(phrase in text for phrase in phrases): raise RuntimeError("Missing search-accounting PDF text")
        (evidence/f"pdf-text-{case}.txt").write_text(text)
        renders.append({"case":case,"pdf":str(pdf.relative_to(ROOT)),"pages":pages,"all_pages_rendered":len(images),"contacts":contacts,"svg_previews":svg_previews,
                        "image_type":"Poppler PDF and Inkscape SVG renders, not browser screenshots","pdf_text_checks":phrases,"visual_observation":"See docs/visual-review-v3.md after actual image inspection."})
        print(f"{case}: {pages} PDF pages rendered, {len(contacts)} contact sheets, two independent SVG renders",flush=True)
    result={"bundles":hashes,"renders":renders,"commands":commands,"files_checked":sum(len(r["files"]) for r in hashes),"svg_parsed":sum(f["svg_parsed"] for r in hashes for f in r["files"]),"pdf_pages_rendered":sum(r["pages"] for r in renders)}
    target.write_text(json.dumps(result,indent=2)+"\n")
    print(f"Verified {len(hashes)} bundles, {result['files_checked']} artifact hashes, {result['svg_parsed']} SVGs; rendered {result['pdf_pages_rendered']} PDF pages.",flush=True)


if __name__=="__main__": main()
