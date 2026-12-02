"""Read the exported PDFs, SVGs, table and manifest. Probe actual raster ink."""
import argparse
import csv
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import fitz
from PIL import Image, ImageOps

MM = 72/25.4
SVG = "{http://www.w3.org/2000/svg}"


def demand(truth, message):
    if not truth:
        raise ValueError(message)


def coordinates(polyline):
    return [tuple(map(float,p.split(","))) for p in polyline.attrib["points"].split()]


def paths(root, kind):
    return [coordinates(p) for p in root.iter(SVG+"polyline") if p.get("class")==kind]


def close(x,y,tol,msg):
    demand(abs(x-y)<=tol, f"{msg}: {x} vs {y} (tolerance {tol})")


def verify(folder):
    manifest = json.loads((folder/"layout.json").read_text())
    job = manifest["job"]
    n = job["gores"]
    R = job["diameter"]/2
    true_L = math.pi*R
    true_area = 4*math.pi*R**2
    table = list(csv.DictReader((folder/"measurements.csv").read_text().splitlines()))
    demand(len(table)==37,"latitude stations")
    for row,mirror in zip(table,reversed(table)):
        lat = math.radians(float(row["latitude_deg"]))
        w = float(row["finished_width_mm"])
        close(w, 2*math.pi*R*math.cos(lat)/n, 0.00002,"model width")
        close(w,float(mirror["finished_width_mm"]),0.00002,"symmetry")
        close(float(row["from_north_mm"]),R*(math.pi/2-lat),0.00002,"meridian distance")
    metrics = manifest["measurements"]
    area_error = abs(metrics["nominal_total_area_mm2"]/true_area-1)
    demand(area_error<0.00005,"integral of area")
    # Independent midpoint integration of the analytic line element.
    expected_seam = true_L*sum(math.hypot(1,math.pi/n*math.cos(math.pi*(i+0.5)/3000))
                               for i in range(3000))/3000
    close(metrics["plane_seam_mm"],expected_seam,0.001,"curved seam")
    tiles = manifest["tiles"]
    master = ET.parse(folder/"master.svg").getroot()
    cut, = paths(master,"cut")
    axis, = paths(master,"axis")
    north,south = axis
    close(math.dist(north,south),true_L,0.0002,"exported axis")
    demand(cut[0]==cut[-1]==north,"closed cut at north pole")
    bottom = cut.index(south)
    right,left = cut[:bottom+1],cut[bottom:]
    demand(all(b[1]>=a[1]-0.0001 for a,b in zip(right,right[1:])), "tab overlap on right side")
    demand(all(b[1]<=a[1] for a,b in zip(left,left[1:])), "reversed left side")
    for x,y in right:
        half = math.pi*R/n*math.sin((y-north[1])/R)
        demand(x>=north[0]+half-0.025,"tab crossed inside nominal boundary")
    for x,y in left:
        close(x, north[0]-math.pi*R/n*math.sin((y-north[1])/R),0.0003,"plain edge")
    ink_ticks = paths(master,"notch")
    demand(len(ink_ticks)==12,"six pairs of mating ticks")
    for i in range(0,len(ink_ticks),2):
        a,b = ink_ticks[i][0],ink_ticks[i+1][0]
        close(a[1],b[1],0.0001,"notch levels")
        close((a[0]+b[0])/2,north[0],0.0001,"notch symmetry")
    P = manifest["page_mm"]
    boxes = []
    sample_count = readback_crosses = 0
    ruler_spans = []
    with fitz.open(folder/"pattern.pdf") as doc:
        demand(len(doc)==len(tiles)+1,"page count")
        for page in doc:
            close(page.rect.width/MM,P[0],0.001,"PDF page width")
            close(page.rect.height/MM,P[1],0.001,"PDF page height")
            scale=4
            pix = page.get_pixmap(matrix=fitz.Matrix(scale/MM,scale/MM),alpha=False)
            im = Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
            grey=ImageOps.grayscale(im)
            pad = math.floor((job["margin"]-0.6)*scale)
            for region in [(0,0,pad,im.height), (im.width-pad,0,im.width,im.height),
                           (0,0,im.width,pad), (0,im.height-pad,im.width,im.height)]:
                demand(grey.crop(region).getextrema()[0]>245, f"ink outside printable margin on page {page.number+1}")
            spans = []
            for path in page.get_drawings():
                for item in path["items"]:
                    if item[0]=="l":
                        _,a,b = item
                        if abs(a.y-b.y)<0.0005 and abs((b.x-a.x)/MM-50)<0.002:
                            spans.append((b.x-a.x)/MM)
            demand(any(spans), "50 mm horizontal PDF vector missing")
            ruler_spans.append(spans[0])
            if not page.number:
                continue
            tile=tiles[page.number-1]
            demand(tile["id"] in page.get_text(),"wrong PDF tile ID")
            root = ET.parse(folder/"tiles"/(tile["id"]+".svg")).getroot()
            close(float(root.attrib["width"][:-2]),P[0],0.0001,"SVG page width")
            close(float(root.attrib["height"][:-2]),P[1],0.0001,"SVG page height")
            trims = [side for side,needed in (("top",tile["row"]>1),("left",tile["column"]>1)) if needed]
            demand(tile["trim_edges"]==trims, "incorrect trim plan")
            label = ("TRIM BOTH: TOP + LEFT" if len(trims)==2 else
                     "TRIM "+trims[0].upper() if trims else "FIRST SHEET  /  KEEP EDGES")
            demand(label in page.get_text(),"PDF missing trim direction")
            demand(any(label in (el.text or "") for el in root.iter(SVG+"text")),"SVG missing trim direction")
            demand(len(paths(root,"trim"))==len(trims),"wrong number of marked trim edges")
            x,y,fw,fh = tile["page_frame_mm"]
            ox,oy = tile["origin_master_mm"]
            boxes.append((ox,oy,fw,fh))
            mapped, = paths(root,"cut")
            demand(len(mapped)==len(cut),"SVG cut path truncated")
            for (gx,gy),(px,py) in zip(cut,mapped):
                close(gx,px-x+ox,0.00012,"SVG x transform")
                close(gy,py-y+oy,0.00012,"SVG y transform")

            def has_ink(px,py):
                cx,cy = round(px*scale),round(py*scale)
                return grey.crop((cx-2,cy-2,cx+3,cy+3)).getextrema()[0]<155

            for gx,gy in cut[::7]+[north,south]:
                if ox+0.7<gx<ox+fw-0.7 and oy+0.7<gy<oy+fh-0.7:
                    demand(has_ink(gx-ox+x,gy-oy+y),f"missing rendered cut on {tile['id']}")
                    sample_count+=1
            for gx,gy in manifest["assembly_crosses_master_mm"]:
                if ox<gx<ox+fw and oy<gy<oy+fh:
                    px,py=gx-ox+x,gy-oy+y
                    demand(has_ink(px-1.5,py) and has_ink(px,py+1.5),"registration cross absent")
                    readback_crosses+=1
            # Pixel endpoints at the short vertical end marks of the printed ruler.
            by=y+fh+9
            for end in (x+1,x+51):
                demand(has_ink(end,by-2),"raster ruler endpoint")
        for gx,gy in cut:
            demand(any(ox+0.5<gx<ox+fw-0.5 and oy+0.5<gy<oy+fh-0.5 for ox,oy,fw,fh in boxes),
                   "point of master outline lost in tiling")
    for a in tiles:
        for b in tiles:
            dx = b["column"]-a["column"]
            dy = b["row"]-a["row"]
            if (dx,dy) in ((1,0),(0,1)):
                k = 0 if dx else 1
                overlap = a["page_frame_mm"][k+2]-(b["origin_master_mm"][k]-a["origin_master_mm"][k])
                close(overlap,job["overlap"],0.0001,"tile overlap")
    return {"tiles":len(tiles),"grid":[tiles[-1]["column"],tiles[-1]["row"]],
            "reconstructed_cut_vertices":len(cut),"raster_cut_probes":sample_count,
            "raster_cross_probes":readback_crosses,"pdf_ruler_mm":[round(x,5) for x in ruler_spans],
            "relative_area_error":round(area_error,9),"measured_seam_mm":round(expected_seam,5),
            "physical_build":"unverified"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(verify(parser.parse_args().directory),indent=2))
