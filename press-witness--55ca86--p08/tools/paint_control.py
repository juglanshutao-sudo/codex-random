"""Rebuild an original spot image and an axial shading inside a tiling pattern."""
from pathlib import Path
import json
import pikepdf as p
from pikepdf import Array as A, Dictionary as D, Name as N
from make_controls import separation, BASE

def build(folder):
    folder.mkdir(exist_ok=True,parents=True)
    with p.open(BASE/"two-inks.pdf") as pdf:
        page=pdf.pages[0].obj
        image=pdf.make_stream(bytes([255,0,128,255]))
        image.Type,image.Subtype=N.XObject,N.Image
        image.Width=image.Height=2
        image.BitsPerComponent=8
        image.ColorSpace=pdf.make_indirect(separation("Image/Ruby",[0,1,.2,0]))
        gradient=D(ShadingType=2,ColorSpace=pdf.make_indirect(separation("Shade Violet",[.7,1,0,0])),
                   Coords=A([0,0,40,0]),Extend=A([True,True]),
                   Function=D(FunctionType=2,Domain=A([0,1]),C0=A([0]),C1=A([1]),N=1))
        shading_pattern=pdf.make_indirect(D(Type=N.Pattern,PatternType=2,Shading=gradient))
        tile=pdf.make_stream(b"/Pattern cs /Grad scn 0 0 40 40 re f")
        tile.Type=N.Pattern
        tile.PatternType=tile.PaintType=tile.TilingType=1
        tile.BBox=A([0,0,40,40])
        tile.XStep=tile.YStep=40
        tile.Resources=D(Pattern=D(Grad=shading_pattern))
        page.Resources=D(XObject=D(Photo=image),Pattern=D(Tile=tile))
        page.Contents=pdf.make_stream(b"q 40 0 0 40 20 60 cm /Photo Do Q\n"
                                      b"/Pattern cs /Tile scn 80 60 80 40 re f\n")
        pdf.save(folder/"image-pattern.pdf",fix_metadata_version=False,deterministic_id=True)
        # A true omission boundary: add an explicit stencil without transparency simulation.
        image_mask=pdf.make_stream(b"\xff")
        image_mask.Type,image_mask.Subtype=N.XObject,N.Image
        image_mask.ImageMask=True
        image_mask.Width=image_mask.Height=image_mask.BitsPerComponent=1
        image.Mask=image_mask
        pdf.save(folder/"masked.pdf",fix_metadata_version=False,deterministic_id=True)
    job=json.loads((BASE/"job.json").read_text())
    job["allowed_spots"]=["Image/Ruby","Shade Violet"]
    (folder/"job.json").write_text(json.dumps(job,indent=2)+"\n")
    job["allowed_spots"]=["Shade Violet"]
    (folder/"hold-job.json").write_text(json.dumps(job,indent=2)+"\n")

if __name__=="__main__":
    build(BASE.parent/"paint")
