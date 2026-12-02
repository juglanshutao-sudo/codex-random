"""Produce deterministic print-shop fixtures. All marks are original vector artwork."""
from pathlib import Path
import json
import pikepdf as p
from pikepdf import Array as A, Dictionary as D, Name as N, String as S

BASE = Path(__file__).resolve().parents[1] / "samples/control"
XMP = b'''<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" xmlns:pdfxid="http://www.npes.org/pdfx/ns/id/" pdfxid:GTS_PDFXVersion="PDF/X-4"/></rdf:RDF></x:xmpmeta>'''

def separation(name, cmyk):
    fn = D(FunctionType=2, Domain=A([0,1]), C0=A([0,0,0,0]), C1=A(cmyk), N=1)
    return A([N.Separation, N('/'+name), N.DeviceCMYK, fn])

def make(variant):
    doc = p.Pdf.new()
    page = doc.add_blank_page(page_size=(240,160)).obj
    page.TrimBox = A([10,10,230,150])
    page.BleedBox = A([1,1,239,159])
    if variant == "missing-bleed":
        del page.BleedBox
    doc.Root.Pages.MediaBox = page.MediaBox
    del page.MediaBox
    if variant == "rotated-unit":
        page.UserUnit = 2
        doc.Root.Pages.Rotate = 90
    profile = doc.make_stream((BASE / "FOGRA39L_coated.icc").read_bytes())
    profile.N = 4
    intent = D(Type=N.OutputIntent, S=N.GTS_PDFX, OutputConditionIdentifier=S("FOGRA39"),
               OutputCondition=S("FOGRA39L Coated"), RegistryName=S("http://www.color.org"),
               DestOutputProfile=profile)
    doc.Root.OutputIntents = A([doc.make_indirect(intent)])
    meta = doc.make_stream(XMP)
    meta.Type, meta.Subtype = N.Metadata, N.XML
    doc.Root.Metadata = meta
    doc.docinfo["/GTS_PDFXVersion"] = S("PDF/X-4")
    doc.docinfo["/Trapped"] = N("/False")
    # Pick fixed centers in unrotated PDF points. Third patch contains explicit overprint.
    colors = D(A=doc.make_indirect(separation("Amber", [0,.6,1,0])),
               V=doc.make_indirect(separation("Violet", [.7,1,0,0])))
    code = b"""/A cs 1 scn 24 62 36 36 re f
/V cs 1 scn 74 62 36 36 re f
/A cs 1 scn 124 62 36 36 re f
q /Over gs /V cs 1 scn 124 62 36 36 re f Q
"""
    # DeviceN has a two-input Type 4 tint transform. Input [A,V] -> [V,A,A,0].
    tint = doc.make_stream(b"{ exch dup 0 }")
    tint.FunctionType, tint.Domain, tint.Range = 4, A([0,1,0,1]), A([0,1]*4)
    colors["/Both"] = doc.make_indirect(A([N.DeviceN, A([N.Amber,N.Violet]),N.DeviceCMYK,tint]))
    code += b"/Both cs 0.5 0.25 scn 174 62 36 36 re f\n"
    if variant == "case-split":
        colors["/Alias"] = doc.make_indirect(separation("amber", [0,.6,1,0]))
        code += b"/Alias cs 1 scn 24 25 22 12 re f\n"
    form = doc.make_stream(code)
    form.Type, form.Subtype, form.BBox = N.XObject, N.Form, A([0,0,240,160])
    form.Resources = D(ColorSpace=colors, ExtGState=D(Over=D(op=True, OP=True, OPM=1)))
    page.Resources = D(XObject=D(Marks=form))
    content = b"q /Marks Do Q\n"
    if variant == "unembedded":
        page.Resources.Font = D(F=doc.make_indirect(D(Type=N.Font,Subtype=N.Type1,BaseFont=N.Helvetica)))
        content += b"BT /F 9 Tf 24 30 Td (Unembedded font) Tj ET\n"
    page.Contents = doc.make_stream(content)
    doc.save(BASE / (variant+".pdf"), min_version="1.6", deterministic_id=True,
             fix_metadata_version=False)

if __name__ == "__main__":
    for variant in ["two-inks","missing-bleed","case-split","unembedded","rotated-unit"]:
        make(variant)
    job = dict(pages=1, trim_mm=[round(220*25.4/72,4),round(140*25.4/72,4)],
               bleed_mm=3, tolerance_mm=0.1, allowed_spots=["Amber","Violet"])
    (BASE/"job.json").write_text(json.dumps(job, indent=2)+"\n")
