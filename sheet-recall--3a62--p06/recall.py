"""Freeze a left-bound, two-up signature run and recall complete duplex sheets."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

import pymupdf as fitz
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

SCHEMA = "sheet-recall/1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@contextmanager
def new_folder(destination):
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"output already exists: {destination}; choose a new directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=destination.parent, prefix=".recall-"))
    try:
        yield stage
        stage.rename(destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def plan(count, capacity, ending):
    if type(count) is not int or count < 1:
        raise ValueError("source must have at least one PDF page")
    if type(capacity) is not int or not 4 <= capacity <= 256 or capacity % 4:
        raise ValueError("signature pages must be a multiple of 4 from 4 to 256")
    if ending not in {"compact", "full"}:
        raise ValueError("last signature must be compact or full")
    sheets = []
    for signature, start in enumerate(range(1, count + 1, capacity), 1):
        occupied = min(capacity, count - start + 1)
        slots = 4 * math.ceil(occupied / 4) if ending == "compact" else capacity
        layers = slots // 4
        for layer in range(layers):
            lo, hi = start + 2 * layer, start + slots - 1 - 2 * layer
            pages = [p if p <= count else None for p in (hi, lo, lo + 1, hi - 1)]
            first_face = 2 * len(sheets) + 1
            sheets.append(dict(signature=signature, depth=layer + 1, layers=layers,
                               front=pages[:2], back=pages[2:], press_faces=[first_face, first_face + 1]))
    return sheets


def pages_requested(spec, count):
    values = set()
    for item in spec.split(","):
        m = re.fullmatch(r"\s*([0-9]{1,12})(?:\s*-\s*([0-9]{1,12}))?\s*", item)
        if not m:
            raise ValueError(f"invalid page selector {item!r}; use e.g. 1,4-7")
        first = int(m[1])
        last = int(m[2] or m[1])
        if not 1 <= first <= last <= count:
            raise ValueError(f"page selector {item!r} outside ascending PDF positions 1..{count}")
        values.update(range(first, last + 1))
    return values


def open_pdf(data):
    doc = fitz.open(stream=data, filetype="pdf")
    if doc.needs_pass or not doc.is_pdf or not len(doc):
        doc.close()
        raise ValueError("expected a readable, unencrypted PDF with pages")
    return doc


def bake_printable_annotations(doc):
    # MuPDF's bake() flattens screen-only annotations too. Filter the *page*
    # array first; it contains widgets and links in addition to markup.
    for page in doc:
        entries = page.annot_xrefs()
        if not entries:
            continue
        keep = []
        for xref, subtype, _ in entries:
            kind, value = doc.xref_get_key(xref, "F")
            flags = int(value) if kind == "int" else 0
            if not flags & fitz.PDF_ANNOT_IS_PRINT or flags & fitz.PDF_ANNOT_IS_HIDDEN:
                continue
            if (subtype in {fitz.PDF_ANNOT_LINK, fitz.PDF_ANNOT_POPUP, fitz.PDF_ANNOT_UNKNOWN}
                    or doc.xref_get_key(xref, "OC")[0] != "null"):
                raise ValueError(f"unsupported printable annotation on PDF position {page.number + 1}; "
                                 "flatten in the authoring application using its print settings first")
            # NoView applies to screen, and Invisible is relevant to unrecognized
            # annotation types. Recognized, printable appearances must survive bake.
            doc.xref_set_key(xref, "F", str(flags & ~(fitz.PDF_ANNOT_IS_NO_VIEW | fitz.PDF_ANNOT_IS_INVISIBLE)))
            keep.append(f"{xref} 0 R")
        doc.xref_set_key(page.xref, "Annots", "[" + " ".join(keep) + "]")
    doc.bake()


def freeze(source, out, capacity=16, ending="compact", job="RUN"):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,31}", job):
        raise ValueError("job ID must be 1-32 ASCII letters, numbers, spaces, dots, dashes or underscores")
    raw = Path(source).read_bytes()
    with open_pdf(raw) as source_doc, fitz.open() as press:
        sheets = plan(len(source_doc), capacity, ending)
        width, height = source_doc[0].rect.width, source_doc[0].rect.height
        if not 0 < width < height < 2 * width:
            raise ValueError("expected portrait logical pages forming a landscape sheet")
        for page in source_doc:
            if abs(page.rect.width - width) > 0.01 or abs(page.rect.height - height) > 0.01:
                raise ValueError(f"PDF position {page.number + 1} has a different visible size")
        bake_printable_annotations(source_doc)
        rotations = [page.rotation for page in source_doc]
        for page in source_doc:
            if page.rotation:
                page.set_rotation(0)
        for sheet in sheets:
            for side in (sheet["front"], sheet["back"]):
                face = press.new_page(width=width * 2, height=height)
                for half, position in enumerate(side):
                    if position is not None and source_doc[position - 1].get_contents():
                        tile = fitz.Rect(half * width, 0, (half + 1) * width, height)
                        face.show_pdf_page(tile, source_doc, position - 1, rotate=-rotations[position - 1])
        press_bytes = press.tobytes(garbage=4, deflate=True, no_new_id=True)
        recipe = dict(schema=SCHEMA, job=job, source_name=Path(source).name, source_sha256=digest(raw),
                      source_pages=len(source_doc), press_sha256=digest(press_bytes),
                      signature_pages=capacity, last_signature=ending,
                      sheet_points=[width * 2, height], sheets=sheets)
    with new_folder(out) as folder:
        (folder / "press.pdf").write_bytes(press_bytes)
        dump(folder / "recipe.json", dict(recipe=recipe, checksum=digest(canonical(recipe))))
    return recipe


def load_run(folder, source=None):
    folder = Path(folder)
    envelope = json.loads((folder / "recipe.json").read_bytes())
    if not isinstance(envelope, dict) or not isinstance(envelope.get("recipe"), dict):
        raise ValueError("invalid recipe envelope")
    recipe = envelope["recipe"]
    if digest(canonical(recipe)) != envelope.get("checksum") or recipe.get("schema") != SCHEMA:
        raise ValueError("recipe checksum or version mismatch; restore the frozen recipe")
    if recipe["sheets"] != plan(recipe["source_pages"], recipe["signature_pages"], recipe["last_signature"]):
        raise ValueError("recipe's sheet positions are inconsistent")
    press_bytes = (folder / "press.pdf").read_bytes()
    if digest(press_bytes) != recipe["press_sha256"]:
        raise ValueError("press.pdf checksum mismatch; restore the original press file")
    if source and digest(Path(source).read_bytes()) != recipe["source_sha256"]:
        raise ValueError("source PDF differs from this run; use the approved run for this edition")
    return recipe, press_bytes


def select_sheets(sheets, requested):
    selected = []
    for sheet in sheets:
        matched = sorted(requested.intersection(sheet["front"] + sheet["back"]))
        if matched:
            next_face = 2 * len(selected) + 1
            selected.append(dict(**sheet, requested=matched, repair_faces=[next_face, next_face + 1]))
    return selected


def ticket(path, receipt):
    paper = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    w, h = A4
    ink, teal = HexColor("#183936"), HexColor("#08786F")

    def label(x, top, s, size=10, font="Helvetica", color=ink):
        paper.setFillColor(color)
        paper.setFont(font, size)
        paper.drawString(x, h - top, s)

    cards = receipt["sheets"]
    for start in range(0, len(cards), 3):
        label(42, 49, "BINDERY  /  REPAIR DESK", 10, "Helvetica-Bold", teal)
        label(42, 94, "Sheet recall", 36, "Times-Bold")
        label(42, 120, f'{receipt["job"]}    /    {len(cards)} physical sheet(s)    /    Ticket {start // 3 + 1} of {math.ceil(len(cards)/3)}')
        label(42, 145, "Print repair.pdf at actual size, 1 page per side, duplex, short-edge flip.")
        label(42, 162, "Keep blank faces. Fold on the vertical centre. Count layers from the outside.")
        label(42, 179, "Left / right below are as viewed facing that side. PAD is added stock.")
        sw, sh = receipt["sheet_points"]
        label(42, 196, f'Sheet stock {sw / 72:.3f} x {sh / 72:.3f} in   /   {sw / 72 * 25.4:.2f} x {sh / 72 * 25.4:.2f} mm')
        for offset, card in enumerate(cards[start:start + 3]):
            y = 235 + offset * 164
            paper.setStrokeColor(teal)
            paper.line(42, h-y, w-42, h-y)
            label(42, y+23, f'SIGNATURE {card["signature"]:02}   /   LAYER {card["depth"]} OF {card["layers"]}', 14, "Helvetica-Bold")
            label(42, y+47, "Repair PDF faces " + " / ".join(map(str, card["repair_faces"])) +
                  "     Frozen press faces " + " / ".join(map(str, card["press_faces"])), 10)
            sides = [" | ".join("PAD" if p is None else str(p) for p in card[side]) for side in ("front", "back")]
            label(42, y+72, "FRONT   " + sides[0] + "         BACK   " + sides[1], 15, "Courier-Bold", teal)
            label(42, y+96, "Called PDF positions   " + ", ".join(str(p) for p in card["requested"]))
            label(42, y+121, "[  ] Faces match       [  ] Reinserted in layer       [  ] Reading order checked")
        label(42, 784, "FROZEN PRESS   " + receipt["press_sha256"][:24], 9, "Courier")
        label(42, 800, "REPAIR PDF     " + receipt["repair_sha256"][:24], 9, "Courier")
        paper.showPage()
    paper.save()


def extract_faces(press_bytes, total_sheets, sheets):
    faces = [n - 1 for sheet in sheets for n in sheet["press_faces"]]
    with open_pdf(press_bytes) as press:
        if len(press) != 2 * total_sheets:
            raise ValueError("frozen press face count differs from recipe")
        if faces == list(range(len(press))):
            return press_bytes
        press.select(faces)
        return press.tobytes(garbage=4, deflate=True, no_new_id=True)


def recall(run, selector, out, source=None):
    recipe, press_bytes = load_run(run, source)
    requested = pages_requested(selector, recipe["source_pages"])
    sheets = select_sheets(recipe["sheets"], requested)
    repaired = extract_faces(press_bytes, len(recipe["sheets"]), sheets)
    receipt = dict(job=recipe["job"], source_sha256=recipe["source_sha256"], press_sha256=recipe["press_sha256"],
                   repair_sha256=digest(repaired), sheet_points=recipe["sheet_points"], requested=sorted(requested),
                   total_run_sheets=len(recipe["sheets"]), sheets=sheets)
    with new_folder(out) as folder:
        (folder / "repair.pdf").write_bytes(repaired)
        dump(folder / "ticket.json", receipt)
        ticket(folder / "ticket.pdf", receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    freeze_p = sub.add_parser("freeze", help="make the production press PDF and seal its position map")
    freeze_p.add_argument("source", type=Path)
    freeze_p.add_argument("--out", type=Path, required=True)
    freeze_p.add_argument("--signature-pages", type=int, default=16)
    freeze_p.add_argument("--last", choices=["compact", "full"], default="compact")
    freeze_p.add_argument("--job", default="RUN")
    recall_p = sub.add_parser("recall", help="extract the original front and back faces for damaged PDF positions")
    recall_p.add_argument("run", type=Path)
    recall_p.add_argument("--pages", required=True, help="1-based PDF positions, e.g. 1,3-5,16")
    recall_p.add_argument("--out", type=Path, required=True)
    recall_p.add_argument("--source", type=Path, help="also check this logical PDF against the frozen edition")
    edition_p = sub.add_parser("edition", help="compare printed faces of two frozen editions and build a replacement ticket")
    edition_p.add_argument("old_run", type=Path)
    edition_p.add_argument("new_run", type=Path)
    edition_p.add_argument("--out", type=Path, required=True)
    edition_p.add_argument("--dpi", choices=[150, 300, 600], type=int, default=300,
                           help="resolution of both RGB paper proofs (default 300 dpi)")
    args = parser.parse_args()
    try:
        if args.command == "freeze":
            result = freeze(args.source, args.out, args.signature_pages, args.last, args.job)
            print(f'{len(result["sheets"])} physical sheets frozen in {args.out}')
        elif args.command == "edition":
            from edition import compare_editions
            result = compare_editions(args.old_run, args.new_run, args.out, args.dpi)
            print(f'{result["mode"]}: print {result["print_sheets"]} sheet(s); '
                  f'withdraw {result["withdraw_sheets"]} old sheet(s); see {args.out}/ticket.pdf')
        else:
            result = recall(args.run, args.pages, args.out, args.source)
            print(f'{len(result["sheets"])} of {result["total_run_sheets"]} sheets -> {args.out}/repair.pdf')
    except (ValueError, KeyError, RuntimeError, OSError) as err:
        parser.exit(2, f"sheet recall: {err}\n")


if __name__ == "__main__":
    main()
