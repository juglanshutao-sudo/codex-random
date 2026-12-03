"""Render individual PDF pages and count non-paper pixels on each physical plate."""
from pathlib import Path
import re
from urllib.parse import unquote_to_bytes
import shutil
import subprocess

PROCESS = {"Cyan","Magenta","Yellow","Black"}

def plate_name(token):
    """Ghostscript writes a literal percent as %25. Decode its filename exactly once."""
    if re.search(r"%(?![0-9a-fA-F]{2})",token):
        raise ValueError("malformed percent escape in "+repr(token))
    raw=unquote_to_bytes(token)
    try:
        return raw.decode("utf-8",errors="strict"),raw.hex()
    except UnicodeDecodeError as exc:
        raise ValueError("non-UTF-8 colorant bytes "+raw.hex()+" in "+repr(token)) from exc

# The device records its normal spot inventory in the same channel as diagnostics.
# Strip complete recognized records; a genuine warning elsewhere still carries weight.
def diagnostic_lines(log):
    declaration=re.compile(r'%%SeparationColor: ".*" 100% ink = (?:[0-9.-]+ ){4}CMYK')
    return [line for line in log.splitlines() if not declaration.fullmatch(line)
            and not line.startswith("%%SeparationName: ")
            and re.search(r"warning|error|repair|substitut|ignoring",line,re.I)]

def render(source, page, folder, dpi):
    folder.mkdir()
    exe = shutil.which("gs")
    if not exe:
        return [], None, "Ghostscript gs is unavailable"
    try:
        from PIL import Image, ImageDraw, ImageOps
    except ImportError:
        return [], None, "Pillow is unavailable; TIFF samples cannot be measured"
    version = subprocess.run([exe,"--version"],capture_output=True,text=True,timeout=10,check=True).stdout.strip()
    args = [exe,"-q","-dSAFER","-dBATCH","-dNOPAUSE","-dPDFSTOPONERROR",
            "-sDEVICE=tiffsep","-dBitsPerComponent=8","-dPrintSpotCMYK=true",
            f"-r{dpi}",f"-dFirstPage={page}",f"-dLastPage={page}","-sOutputFile=plate.tif","-f",str(source)]
    try:
        run = subprocess.run(args,cwd=folder,capture_output=True,timeout=90)
        log = (run.stdout+run.stderr).decode("utf-8",errors="replace")
        (folder/"renderer.log").write_text(log)
        if run.returncode:
            return [], version, "Ghostscript exited "+str(run.returncode)+". See renderer.log"
    except subprocess.TimeoutExpired:
        return [],version,"Ghostscript exceeded 90 seconds"
    plates = []
    for f in sorted(folder.glob("*.tif")):
        if f.name=="plate.tif":
            continue
        match = re.fullmatch(r"plate(?:\((.+)\)|\.(Cyan|Magenta|Yellow|Black))\.tif",f.name,re.DOTALL)
        if not match:
            return plates,version,"Unrecognized renderer plate filename: "+f.name
        try:
            name,raw_hex = plate_name(match.group(1) or match.group(2))
        except ValueError as exc:
            return plates,version,"Unresolved renderer colorant identity: "+str(exc)
        if any(plate["ink"]==name for plate in plates):
            return plates,version,"Ambiguous repeated colorant identity: "+repr(name)
        with Image.open(f) as im:
            if im.mode!="L":
                return plates,version,"Unsupported TIFF mode "+im.mode
            histogram = im.histogram()
            plates.append(dict(ink=name,kind="process" if name in PROCESS else "spot",
                colorant_bytes_hex=raw_hex,file=folder.name+"/"+f.name,dimensions_px=list(im.size),
                marked_pixels=sum(histogram[:255]),min_sample=next(i for i,n in enumerate(histogram) if n)))
    if not PROCESS.issubset({s["ink"] for s in plates}):
        return plates,version,"Incomplete process-plate set"
    ordered=sorted(plates,key=lambda z:(z["kind"]!="spot",z["ink"]))
    sheet=Image.new("RGB",(600,36+((len(ordered)+2)//3)*160),"#f1f1ec")
    draw=ImageDraw.Draw(sheet)
    draw.text((10,10),f"PAGE {page}    /    PLATE PROOF    /    {dpi} DPI    /    DARK = INK",fill="#242623")
    for i,plate in enumerate(ordered):
        x=(i%3)*200+10
        y=(i//3)*160+36
        with Image.open(folder.parent/plate["file"]) as im:
            thumb=ImageOps.contain(im,(178,108))
            sheet.paste(thumb,(x+(178-thumb.width)//2,y))
        label="".join(ch if ch.isprintable() else repr(ch)[1:-1] for ch in plate["ink"])
        draw.text((x,y+110),label[:28],fill="#242623")
        draw.text((x,y+126),str(plate["marked_pixels"])+" marked pixels",fill="#454840")
    sheet.save(folder/"proof.png")
    if diagnostic_lines(log):
        return plates,version,"Renderer diagnostics require review; see renderer.log"
    return plates,version,None
