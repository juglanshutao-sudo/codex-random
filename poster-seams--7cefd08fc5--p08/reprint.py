"""Extract damaged sheets, without rescaling or decoding their artwork."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError

TILE_ID = re.compile(r"R[1-9][0-9]*C[1-9][0-9]*")


def extract_sheets(original, ids, expected_digest=None, manifest=None):
    digest = sha256(original).hexdigest()
    if expected_digest is not None and digest != expected_digest:
        raise ValueError("The original PDF checksum does not match the job. Select its original tiles.pdf.")
    if not ids or any(not isinstance(x,str) or not TILE_ID.fullmatch(x) for x in ids):
        raise ValueError("Choose tile IDs such as R1C1 or R2C2.")
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate tile ID in the selection.")
    reader = PdfReader(BytesIO(original), strict=True)
    if (reader.metadata or {}).get("/Title") != "Poster Seams | Actual-size sheets":
        raise ValueError("This file is not an original Poster Seams tiles.pdf.")
    if not 1 <= len(reader.pages) <= 256:
        raise ValueError("Original print job must contain 1 to 256 sheets.")
    if manifest is not None and len(manifest["tiles"]) != len(reader.pages):
        raise ValueError("Manifest and PDF page counts differ.")
    pages = {}
    for index, page in enumerate(reader.pages):
        names = [s.strip() for s in page.extract_text().splitlines() if TILE_ID.fullmatch(s.strip())]
        if len(names) != 1 or names[0] in pages:
            raise ValueError(f"Cannot identify an original sheet on PDF page {index+1}.")
        name = names[0]
        if manifest is not None:
            physical = [float(page.mediabox.width)*25.4/72, float(page.mediabox.height)*25.4/72]
            if name != manifest["tiles"][index]["id"] or any(abs(a-b)>.001 for a,b in zip(physical,manifest["paper_mm"],strict=True)):
                raise ValueError("Manifest tile IDs or paper dimensions do not match the PDF.")
        pages[name] = page
    missing = [name for name in ids if name not in pages]
    if missing:
        raise ValueError("Unknown tile IDs: " + ", ".join(missing) + ". Available: " + ", ".join(pages))
    writer = PdfWriter()
    writer.add_metadata({"/Title":"Poster Seams | Replacement sheets","/Subject":"Original SHA-256 " + digest})
    for name in ids:
        writer.add_page(pages[name])
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description="Reprint named sheets from an archived Poster Seams PDF.")
    parser.add_argument("original",type=Path,help="original full tiles.pdf")
    parser.add_argument("ids",nargs="+",help="tile IDs in desired print order")
    parser.add_argument("--manifest",type=Path,help="coordinate manifest; defaults to manifest.json next to PDF")
    parser.add_argument("--out",type=Path,required=True,help="new replacement PDF file")
    args = parser.parse_args()
    try:
        original = args.original.read_bytes()
        manifest_path = args.manifest or args.original.with_name("manifest.json")
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() or args.manifest else None
        expected = manifest.get("tiles_pdf_sha256") if manifest is not None else None
        replacement = extract_sheets(original,args.ids,expected,manifest)
        with args.out.open("xb") as stream:
            stream.write(replacement)
        check = "matched manifest SHA-256" if expected else "original identified by its printed IDs (no archived checksum)"
        print(f"{len(args.ids)}/{len(PdfReader(BytesIO(original)).pages)} sheets ({', '.join(args.ids)}); {check}. {args.out}")
    except (OSError,ValueError,TypeError,KeyError,PyPdfError) as error:
        parser.exit(2,f"reprint: {error}\n")


if __name__=="__main__":
    main()
