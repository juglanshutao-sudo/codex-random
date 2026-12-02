"""Write immutable review packets and explicitly approved corrected pages."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import hashlib
from io import BytesIO
import json
import math
import tempfile

from PIL import Image, ImageDraw, ImageFont

from .estimate import digest, estimate, load_model, load_page
from .research import dump


@contextmanager
def new_folder(target):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError(f"Destination already exists: {target}")
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        packet = Path(temp) / "packet"
        packet.mkdir()
        yield packet
        packet.rename(target)


def correct(page, source_skew):
    return page.rotate(-source_skew, Image.Resampling.BICUBIC, expand=True, fillcolor="white")


def comparison(original, corrected, angle, status):
    width, height, gutter = 450, 500, 22
    canvas = Image.new("RGB", (width * 2 + gutter * 3, height + 100), "#e8e5df")
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.load_default(size=20)
    small = ImageFont.load_default(size=15)
    draw.text((gutter, 12), "MARGIN COMPASS   /   Deskew review", fill="#1d363b", font=title)
    for n, (page, label) in enumerate(((original, "Source"), (corrected, "Rendered preview"))):
        x = gutter + n * (width + gutter)
        draw.text((x, 45), label, font=small, fill="#234850")
        thumb = page.copy()
        thumb.thumbnail((width, height), Image.Resampling.LANCZOS)
        canvas.paste(thumb, (x + (width - thumb.width) // 2, 70))
    note = "No angle suggested" if angle is None else f"Applied rotation {(-angle):+.3f} deg CCW"
    draw.text((gutter, height + 73), f"{status}   /   {note}", font=small, fill="#234850")
    return canvas


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def snapshot(source):
    data = Path(source).read_bytes()
    return load_page(BytesIO(data)), hashlib.sha256(data).hexdigest()


def inspect(source, target, model_path):
    page, input_hash = snapshot(source)
    proposal = estimate(page, load_model(model_path))
    angle = proposal["source_skew_ccw_deg"]
    preview = correct(page, angle or 0.0)
    with new_folder(target) as folder:
        comparison(page, preview, angle, proposal["status"]).save(folder / "preview.png")
        record = {"schema": 1, "kind": "margin-compass-review", "created_utc": utc_now(),
                  "source_name": Path(source).name, "input_sha256": input_hash,
                  "source_size": list(page.size), "model_sha256": digest(model_path),
                  "preview_sha256": digest(folder / "preview.png"), **proposal}
        dump(folder / "review.json", record)
    return record


def export(source, review_path, target, operator, override=None, note=None):
    if not operator.strip():
        raise ValueError("Supply a reviewer name or initials")
    review = json.loads(Path(review_path).read_text())
    if review.get("kind") != "margin-compass-review" or review.get("schema") != 1:
        raise ValueError("Unrecognized review record")
    page, input_hash = snapshot(source)
    if input_hash != review["input_sha256"]:
        raise ValueError("Source bytes no longer match the reviewed input")
    manual = override is not None
    if manual and not (note and note.strip()):
        raise ValueError("An override needs a short reason with --note")
    if not manual and (review["status"] != "suggested" or review["source_skew_ccw_deg"] is None):
        raise ValueError("Manual review required; choose --angle and provide --note")
    angle = override if manual else review["source_skew_ccw_deg"]
    if not math.isfinite(angle) or abs(angle) > 45:
        raise ValueError("Source skew must be finite and within 45 degrees")
    final = correct(page, angle)
    with new_folder(target) as folder:
        final.save(folder / "corrected.png")
        with Image.open(folder / "corrected.png") as reread:
            reread.load()
            size = list(reread.size)
        record = {"schema": 1, "kind": "margin-compass-export", "created_utc": utc_now(),
                  "review_sha256": digest(review_path), "source_name": review["source_name"],
                  "input_sha256": review["input_sha256"], "model_sha256": review["model_sha256"],
                  "suggested_source_skew_ccw_deg": review["source_skew_ccw_deg"],
                  "review_status": review["status"], "review_reasons": review["reasons"],
                  "decision": "override" if manual else "accepted", "reviewer": operator.strip(),
                  "note": note, "confirmed_source_skew_ccw_deg": angle,
                  "applied_rotation_ccw_deg": -angle, "resampling": "bicubic / expand / white",
                  "source_size": list(page.size), "output_size": size,
                  "output_sha256": digest(folder / "corrected.png")}
        dump(folder / "provenance.json", record)
    return record
