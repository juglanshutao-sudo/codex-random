"""Read two registered impressions and measure the difference in their printed tone."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

def read_plate(folder, state, width, height):
    """Verify the plate crop against the archived hash before measuring."""
    name = state["file"]
    if not isinstance(name, str) or Path(name).name != name:
        raise ValueError("invalid proof filename in edition")
    margin = max(20, round(width * .075))
    with Image.open(folder / name) as framed:
        if framed.mode != "RGB" or framed.width != width + 2 * margin or framed.height < height + margin:
            raise ValueError(f"unexpected proof dimensions or color mode in {name}")
        plate = framed.crop((margin, margin, margin + width, margin + height))
    if hashlib.sha256(plate.tobytes()).hexdigest() != state["plate_rgb_sha256"]:
        raise ValueError(f"plate hash mismatch in {name}")
    return np.asarray(plate.convert("L"), dtype=np.int16)

def detail_sheet(before, after, change, earlier, later, dpi, center):
    """Nearest-neighbor enlargement preserves tooth registration and single-pixel marks."""
    height, width = before.shape
    block, zoom = 64, 4
    left = min(max(0, round(center[0] * (width - 1)) - block//2), width - block)
    top = min(max(0, round(center[1] * (height - 1)) - block//2), height - block)
    sheet = Image.new("RGB", (840, 388), (244,238,224))
    draw = ImageDraw.Draw(sheet)
    small = ImageFont.load_default(size=14)
    title = ImageFont.load_default(size=23)
    draw.text((20,12), "Registered plate detail", font=title, fill=(47,47,42))
    draw.text((20,44), f"Crop ({left}, {top})   /   64 x 64 source px   /   4x nearest-neighbor", font=small, fill=(129,76,48))
    labels = (f"State {earlier}", f"State {later}", "Luminance gain   /   0-255")
    for i, (field, label) in enumerate(zip((before, after, change), labels)):
        tile = field[top:top+block, left:left+block].astype("uint8")
        enlarged = Image.fromarray(tile).resize((block*zoom,block*zoom), Image.Resampling.NEAREST)
        x = 20 + i*272
        sheet.paste(enlarged, (x,71))
        draw.text((x,332), label, font=small, fill=(47,47,42))
    draw.line((20,365,20+16*zoom,365), fill=(47,47,42), width=3)
    draw.text((94,356), f"16 source px   /   {16*25.4/dpi:.2f} mm on the plate at {dpi} dpi", font=small, fill=(47,47,42))
    return sheet, [left, top, left+block, top+block]

def compare(folder, earlier, later, threshold, dest, center=(.5,.5)):
    if any(not 0 <= coordinate <= 1 for coordinate in center):
        raise ValueError("detail center must be two normalized coordinates in [0,1]")
    data = json.loads((folder / "edition.json").read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") != 1:
        raise ValueError("expected an edition folder with a version 1 manifest")
    if not 1 <= threshold <= 255:
        raise ValueError("threshold must be 1–255 gray levels")
    width, height, dpi = (data[key] for key in ("plate_width_px", "plate_height_px", "dpi"))
    if not (type(width) is int and 240 <= width <= 1800 and height == round(width * .72)
            and type(dpi) is int and 72 <= dpi <= 1200):
        raise ValueError("invalid plate geometry or dpi in edition")
    states = data["states"]
    if not isinstance(states,list) or not 0 <= earlier < later < len(states):
        raise ValueError("state numbers must increase and exist in this edition")
    if dest.exists():
        raise ValueError(f"destination exists: {dest}")
    before, after = (read_plate(folder, states[i], width, height) for i in (earlier, later))
    change = after - before
    if change.min() < 0:
        raise ValueError("registered proofs darken locally; expected a burnished plate sequence")
    active = change >= threshold
    pixels = int(active.sum())
    bbox = None
    if pixels:
        ys, xs = np.nonzero(active)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max())+1, int(ys.max())+1]
    detail, crop = detail_sheet(before, after, change, earlier, later, dpi, center)
    report = {
        "format": 1, "seed": data["seed"], "from_state": earlier, "to_state": later,
        "from_plate_sha256": states[earlier]["plate_rgb_sha256"],
        "to_plate_sha256": states[later]["plate_rgb_sha256"],
        "plate_size_px": [width, height], "dpi": dpi, "threshold_gray_levels": threshold,
        "qualified_pixels": pixels, "plate_fraction": pixels / active.size,
        "nominal_area_mm2": pixels * (25.4 / dpi)**2,
        "bbox_xyxy_exclusive": bbox, "mean_lift": float(change.mean()),
        "max_lift": int(change.max()), "detail_bbox_xyxy_exclusive": crop,
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=dest.parent, prefix=".burr-comparison-"))
    try:
        detail.save(stage/"detail.png", dpi=(dpi,dpi))
        Image.fromarray(change.astype("uint8")).save(stage/"lift.png", dpi=(dpi,dpi))
        Image.fromarray((active * 255).astype("uint8")).save(stage/"threshold.png", dpi=(dpi,dpi))
        (stage/"change.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
        stage.rename(dest)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
