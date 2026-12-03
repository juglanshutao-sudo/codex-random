"""Compare the printed faces of two verified runs at matching physical positions."""
import hashlib
import shutil
import subprocess
import tempfile

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from recall import digest, dump, extract_faces, load_run, new_folder, open_pdf


def paper_proofs(gs, pdf, recipe, dpi):
    with open_pdf(pdf) as doc:
        expected = recipe["sheet_points"]
        if len(doc) != len(recipe["sheets"]) * 2 or any(
            abs(p.rect.width - expected[0]) > .01 or abs(p.rect.height - expected[1]) > .01 for p in doc
        ):
            raise ValueError("frozen press geometry or face count differs from recipe")
    command = [gs, "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-dPrinted=true",
               "-dUseCropBox", "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4",
               "-sDEVICE=ppmraw", f"-r{dpi}", "-sOutputFile=%stdout", "-sstdout=%stderr", "-f", "-"]
    result = []
    # Read one band at a time. A 448-page job otherwise produces gigabytes of proof data.
    with tempfile.TemporaryFile() as input_pdf, tempfile.TemporaryFile() as errors:
        input_pdf.write(pdf)
        input_pdf.seek(0)
        with subprocess.Popen(command, stdin=input_pdf, stdout=subprocess.PIPE, stderr=errors) as proc:
            try:
                for _ in range(2 * len(recipe["sheets"])):
                    if proc.stdout.readline() != b"P6\n":
                        raise ValueError("Ghostscript returned an incomplete RGB paper proof")
                    dims = proc.stdout.readline()
                    while dims.startswith(b"#"):
                        dims = proc.stdout.readline()
                    width, height = map(int, dims.split())
                    if min(width, height) < 1 or proc.stdout.readline().strip() != b"255":
                        raise ValueError("unexpected Ghostscript proof dimensions or color depth")
                    remaining = width * height * 3
                    sha = hashlib.sha256(f"RGB8 {width}x{height}\n".encode())
                    while remaining:
                        block = proc.stdout.read(min(remaining, 1 << 20))
                        if not block:
                            raise ValueError("Ghostscript truncated a printed face")
                        remaining -= len(block)
                        sha.update(block)
                    result.append(sha.hexdigest())
                surplus = proc.stdout.read(1)
                if surplus:
                    raise ValueError("Ghostscript emitted more faces than the recipe")
                if proc.wait():
                    errors.seek(0)
                    raise ValueError("Ghostscript failed: " + errors.read(500).decode(errors="replace"))
            finally:
                proc.stdout.close()
                if proc.poll() is None:
                    proc.kill()
    return result


def position_map(recipe, proofs):
    result = {}
    for s in recipe["sheets"]:
        result[(s["signature"], s["depth"])] = {
            "layers": s["layers"], "front": s["front"], "back": s["back"],
            "press_faces": s["press_faces"], "proofs": [proofs[n - 1] for n in s["press_faces"]]}
    return result


def compare_editions(old_run, new_run, out, dpi=300):
    if dpi not in (150, 300, 600):
        raise ValueError("proof resolution must be 150, 300 or 600 dpi")
    old, before = load_run(old_run)
    new, after = load_run(new_run)
    gs = shutil.which("gs")
    if not gs:
        raise ValueError("edition comparison requires Ghostscript; install gs and run again")
    gs_version = subprocess.check_output([gs, "--version"], text=True).strip()
    prior = paper_proofs(gs, before, old, dpi)
    same_press = (before == after and old["sheet_points"] == new["sheet_points"]
                  and len(old["sheets"]) == len(new["sheets"]))
    current = prior if same_press else paper_proofs(gs, after, new, dpi)
    old_map, new_map = position_map(old, prior), position_map(new, current)
    incompatible = []
    if old["sheet_points"] != new["sheet_points"]:
        incompatible.append("sheet dimensions changed")
    if old["signature_pages"] != new["signature_pages"]:
        incompatible.append("signature capacity changed")
    actions = []
    print_sheets = []
    for key in sorted(old_map.keys() | new_map.keys()):
        left, right = old_map.get(key), new_map.get(key)
        changed = []
        if left is None:
            action = "add"
        elif right is None:
            action = "withdraw"
        else:
            changed = [side for side, a, b in zip(("front", "back"), left["proofs"], right["proofs"]) if a != b]
            action = "replace" if changed or incompatible else "keep"
        row = dict(signature=key[0], depth=key[1], action=action, changed_faces=changed, old=left, new=right)
        if action in ("add", "replace"):
            n = 2 * len(print_sheets) + 1
            row["repair_faces"] = [n, n + 1]
            print_sheets.append(right)
        actions.append(row)
    job_fields = ("job", "source_sha256", "press_sha256", "sheet_points", "signature_pages", "source_pages")
    report = dict(mode="full rebuild" if incompatible else "position comparison", incompatible=incompatible,
                  old={k: old[k] for k in job_fields}, new={k: new[k] for k in job_fields},
                  proof=dict(renderer="Ghostscript", version=gs_version, dpi=dpi, device="ppmraw", color="RGB8",
                             antialias=4, intent="Printed", digest="SHA-256 of dimensions and raster"),
                  print_sheets=len(print_sheets), withdraw_sheets=sum(row["action"] in ("withdraw", "replace") for row in actions),
                  kept_sheets=sum(r["action"] == "keep" for r in actions), actions=actions)
    with new_folder(out) as folder:
        if print_sheets:
            pdf = extract_faces(after, len(new["sheets"]), print_sheets)
            if pdf == after:
                report["repair_proof"] = "byte-identical complete new press PDF"
            else:
                subset = {"sheets": print_sheets, "sheet_points": new["sheet_points"]}
                expected_proofs = [value for sheet in print_sheets for value in sheet["proofs"]]
                if paper_proofs(gs, pdf, subset, dpi) != expected_proofs:
                    raise ValueError("extracted repair faces differ from the new frozen press paper proof")
                report["repair_proof"] = "rendered repair faces equal the selected new press faces"
            (folder / "repair.pdf").write_bytes(pdf)
            report["repair_sha256"] = digest(pdf)
        dump(folder / "ticket.json", report)
        edition_ticket(folder / "ticket.pdf", report)
    return report


def edition_ticket(path, report):
    c = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    w, h = A4
    teal, ink = HexColor("#08786F"), HexColor("#183936")

    def line(x, y, value, size=10, font="Helvetica", color=ink):
        c.setFont(font, size)
        c.setFillColor(color)
        c.drawString(x, h-y, value)

    rows = [r for r in report["actions"] if r["action"] != "keep"]
    groups = [rows[n:n+4] for n in range(0, len(rows), 4)] or [[]]
    for i, group in enumerate(groups, 1):
        line(42, 44, "BINDERY  /  EDITION CHANGE", 10, "Helvetica-Bold", teal)
        line(42, 84, "Replace an edition", 32, "Times-Bold")
        for y, side in ((110, "old"), (126, "new")):
            run = report[side]
            sw, sh = run["sheet_points"]
            line(42, y, f'{side.upper():3}  {run["job"]}   /   press {run["press_sha256"][:16]}   /   {sw/72:.3f} x {sh/72:.3f} in')
        line(42, 150, f'Print {report["print_sheets"]} new   /   Withdraw {report["withdraw_sheets"]} old   /   '
             f'Keep {report["kept_sheets"]}   /   Ticket {i} of {len(groups)}', 12, "Helvetica-Bold")
        if report["incompatible"]:
            line(42, 174, "REBUILD THE WHOLE BOOK", 12, "Helvetica-Bold", teal)
            line(42, 191, "Withdraw the complete old block. Assemble the complete new block on the new stock.")
            line(42, 208, "Reason: " + ", ".join(report["incompatible"]))
        elif rows:
            line(42, 174, "At each listed position, remove the OLD sheet and/or insert the NEW one as indicated.")
            line(42, 191, "Keep every unlisted position. Count each signature's layers from the outside.")
        else:
            line(42, 174, "No sheets to print or withdraw. Keep the assembled book.")
        if report["print_sheets"]:
            line(42, 227, "Print repair.pdf: actual size, 1 page per side, duplex, short-edge flip. Keep blank faces.")
        else:
            line(42, 227, "No repair.pdf is required for this change.")
        for j, row in enumerate(group):
            y = 252 + j * 119
            c.setStrokeColor(teal)
            c.line(42, h-y, w-42, h-y)
            line(42, y+21, f'{row["action"].upper()}   /   SIGNATURE {row["signature"]:02}    LAYER {row["depth"]}',
                 13, "Helvetica-Bold", teal)
            for dy, side in ((41, "old"), (57, "new")):
                entry = row[side]
                if entry:
                    faces = " / ".join(map(str, entry["press_faces"]))
                    pairs = [" | ".join("PAD" if p is None else str(p) for p in entry[face]) for face in ("front", "back")]
                    line(42, y+dy, f'{side.upper()}   {entry["layers"]} layers in signature    press {faces}    front {pairs[0]}    back {pairs[1]}')
            if "repair_faces" in row:
                line(42, y+78, "Insert repair PDF faces  " + " / ".join(map(str, row["repair_faces"])), 11, "Helvetica-Bold")
            else:
                line(42, y+78, "Withdraw only. This position is absent from the new book.", 10, "Helvetica-Bold")
            line(42, y+99, "[  ] Physical position checked     [  ] Action complete")
        proof = report["proof"]
        line(42, 790, f'PAPER PROOF   Ghostscript {proof["version"]}   /   {proof["dpi"]} dpi RGB   /   see ticket.json for full SHA-256', 9, "Courier")
        c.showPage()
    c.save()
