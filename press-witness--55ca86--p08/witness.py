#!/usr/bin/env python3
"""Open a local print handoff and write a portable object and plate receipt."""
import argparse
import collections
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

VERSION = "3.0"
LIMITS = [
    "Shop intake subset only. Full ISO 15930-7 conformance and press matching require independent checks.",
    "Checks raw PDF page rectangles and job dimensions. Marks and design coverage in bleed are outside scope.",
    "Font check reads referenced program streams, without glyph, subset or shaping validation.",
    "ICC check covers header and condition identifier. Transform tables, press suitability and ICC authenticity require further validation.",
    "Static ink evidence includes page/invoked Form resources, image color spaces, colored tiling patterns and axial/radial shading color spaces. It describes source identity, not per-object device plate coverage. Image samples, shading functions, masks and blending are not simulated.",
    "Renderer plate names and nonwhite pixels describe this tiffsep configuration. Unrendered pages have unknown actual ink.",
]
def load_job(path):
    job=json.loads(path.read_text())
    if not isinstance(job,dict):
        raise ValueError("job must be a JSON object")
    keys={"pages","trim_mm","bleed_mm","tolerance_mm","allowed_spots"}
    if keys!=set(job):
        raise ValueError("job fields must be exactly "+", ".join(sorted(keys)))
    def finite(x):
        return type(x) in (int,float) and math.isfinite(x)
    if type(job["pages"])!=int or job["pages"]<1:
        raise ValueError("pages must be a positive integer")
    dims=job["trim_mm"]
    if not isinstance(dims,list) or len(dims)!=2 or not all(finite(x) and x>0 for x in dims):
        raise ValueError("trim_mm requires positive finite [width,height]")
    for k in ("bleed_mm","tolerance_mm"):
        if not finite(job[k]) or job[k]<0:
            raise ValueError(k+" must be finite and nonnegative")
    inks=job["allowed_spots"]
    if not isinstance(inks,list) or not all(isinstance(x,str) and x.strip() for x in inks) or len(set(inks))!=len(inks):
        raise ValueError("allowed_spots must contain unique nonempty strings")
    return job

def pages_arg(spec,count):
    if spec=="all":
        return set(range(1,count+1))
    if spec=="none":
        return set()
    try:
        values={int(x) for x in spec.split(",")}
    except ValueError as exc:
        raise ValueError("--pages accepts all, none, or comma-separated 1-based page numbers") from exc
    if not values or min(values)<1 or max(values)>count:
        raise ValueError("--pages includes page outside 1.."+str(count))
    return values

def save(folder,report,rows):
    (folder/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    fields=["page","ink","kind","allowed","declared","plate_status","marked_pixels","file"]
    with (folder/"inks.csv").open("w",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    fields=["page","context","object","kind","family","color_space","detail"]
    with (folder/"paint-sources.csv").open("w",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=fields)
        writer.writeheader()
        for check in report["checks"]:
            if check["rule"]!="content.coverage":
                continue
            evidence=check["evidence"]
            for source in evidence.get("paint_sources",[]):
                space=source.get("color_space",{})
                detail={k:v for k,v in source.items() if k not in {"context","object","kind","color_space"}}
                writer.writerow(dict(page=check["page"],context=source["context"],object=source["object"],
                                     kind=source["kind"],family=space.get("family",""),color_space=json.dumps(space,ensure_ascii=False),
                                     detail=json.dumps(detail,ensure_ascii=False)))
            for gap in evidence.get("uninspected",[]) or ([evidence["reason"]] if "reason" in evidence else []):
                writer.writerow(dict(page=check["page"],object=check["object"],kind="uninspected",detail=gap))
    lines=[f"PRESS WITNESS {VERSION}  |  {report['input']['name']}",
           f"SUBSET INTAKE  {report['disposition']}   {dict(report['counts'])}",
           "Full ISO 15930-7 conformance requires separate validation.",""]
    for check in report["checks"]:
        scope="document" if check["page"] is None else "page "+str(check["page"])
        lines.append(f"{check['state']:7} {scope:10} {check['object']:12} {check['rule']}")
        if check["state"]!="pass":
            lines.append("        "+json.dumps(check["evidence"],ensure_ascii=False))
    lines.extend(["","JSON contains coordinates, object references, ICC digest and ink evidence. inks.csv lists allowed, declared and rendered inks. paint-sources.csv traces image and pattern color-space evidence."])
    (folder/"handoff.txt").write_text("\n".join(lines)+"\n")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf",type=Path)
    parser.add_argument("job",type=Path)
    parser.add_argument("--out",type=Path,required=True,help="new directory; existing paths are preserved")
    parser.add_argument("--pages",default="all",help="render all, none, or a comma-separated list such as 1,3")
    parser.add_argument("--dpi",type=int,default=72)
    args=parser.parse_args()
    try:
        import pikepdf
        from presscheck import inspect, result, RULES, PROCESS
        from separations import render
    except ImportError as exc:
        print(f"Required object-inspection dependency unavailable: {exc}. Install requirements.txt or Debian python3-pikepdf.",file=sys.stderr)
        return 3
    try:
        source=args.pdf.resolve(strict=True)
        job=load_job(args.job)
        if not 36<=args.dpi<=300:
            raise ValueError("--dpi must be in 36..300")
        if args.out.exists():
            raise ValueError("--out must point to a new directory")
        try:
            checks,decl,count,pdf_version,warnings=inspect(source,job)
        except (pikepdf.PasswordError,pikepdf.PdfError) as exc:
            raise ValueError("PDF structure unreadable, encrypted, or password required; page and color evidence unavailable: "+str(exc)) from exc
        selected=pages_arg(args.pages,count)
        rows=[]
        config=dict(device="tiffsep",bits_per_component=8,dpi=args.dpi,selected_pages=sorted(selected),
                    profile="Ghostscript device defaults; embedded PDF color spaces processed by renderer",version=None)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as temporary:
            out=Path(temporary)/"receipt"
            out.mkdir()
            for page in range(1,count+1):
                obj=next(c["object"] for c in checks if c["page"]==page)
                plates=[]
                reason="Page not requested for rendering"
                if page in selected:
                    try:
                        plates,version,reason=render(source,page,out/f"page-{page:04d}",args.dpi)
                        if version:
                            config["version"]=version
                    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
                        reason=str(exc)
                by_ink={p["ink"]:p for p in plates}
                unexpected=sorted(p["ink"] for p in plates if p["kind"]=="spot" and p["marked_pixels"] and p["ink"] not in job["allowed_spots"])
                checks.append(result("ink.rendered",None if reason else not unexpected,page,obj,
                                     reason=reason,plates=plates,unexpected=unexpected))
                for name in sorted(set(job["allowed_spots"])|set(decl.get(page,[]))|set(by_ink)):
                    plate=by_ink.get(name)
                    status="marked" if plate and plate["marked_pixels"] else "blank" if plate else "unknown" if reason else "absent"
                    rows.append(dict(page=page,ink=name,kind="process" if name in PROCESS else "spot",
                                     allowed=name in PROCESS or name in job["allowed_spots"],declared=name in decl.get(page,[]),
                                     plate_status=status,marked_pixels=plate["marked_pixels"] if plate else "",file=plate["file"] if plate else ""))
            counts=collections.Counter(c["state"] for c in checks)
            if warnings:
                checks.append(result("parser.diagnostics",None,None,"document",warnings=warnings))
                counts["unknown"]+=1
            state="HOLD" if counts["fail"] else "REVIEW" if counts["unknown"] else "PASS (subset)"
            with source.open("rb") as f:
                digest=hashlib.file_digest(f,"sha256").hexdigest()
            report=dict(version=VERSION,input=dict(name=source.name,sha256=digest,pdf_version=pdf_version,pages=count),
                        job=job,disposition=state,counts=counts,renderer=config,parser="pikepdf "+pikepdf.__version__,
                        rules=RULES,limits=LIMITS,checks=checks)
            save(out,report,rows)
            if args.out.exists():
                raise ValueError("--out was created concurrently")
            out.rename(args.out)
        print(f"{state} | {count} page(s) | {dict(counts)} | {args.out/'handoff.txt'}")
        return 1 if counts["fail"] or counts["unknown"] else 0
    except (OSError,ValueError,TypeError,pikepdf.PdfError) as exc:
        print(f"Input/output error: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
