"""Propose text-line boxes inside editor-selected page zones."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter1d, label
from scipy.signal import find_peaks


def boxes_for_zone(image, zone, pitch, mask_function):
    x0, y0, x1, y1 = zone
    cut = np.asarray(image.crop(zone))
    if len(np.unique(cut)) < 2:
        return []
    mask = mask_function(cut)
    profile = mask.sum(axis=1).astype(float)
    smooth = gaussian_filter1d(profile, max(1.0, pitch / 12.0))
    # Zero padding lets the first or last row be a peak in a tightly drawn zone.
    padded = np.pad(smooth, 1)
    peaks = find_peaks(padded, height=max(2.0, .015 * cut.shape[1]),
                       prominence=max(1.0, .06 * padded.max()),
                       distance=max(2, round(.65 * pitch)))[0] - 1
    boxes = []
    for i, peak in enumerate(peaks):
        start = max(0, peak - round(.65*pitch))
        end = min(cut.shape[0], peak + round(.65*pitch)+1)
        # Choose a valley between two neighboring lines. Keep distant paragraphs apart.
        if i > 0:
            last = peaks[i-1]
            start = max(start, int(last + np.argmin(smooth[last:peak+1]) + 1))
        if i + 1 < len(peaks):
            following = peaks[i+1]
            end = min(end, int(peak + np.argmin(smooth[peak:following+1]) + 1))
        # Ink near a cut can belong to a descender from the preceding line.
        # Keep connected components that reach the central stroke band.
        components, _ = label(mask[start:end], structure=np.ones((3, 3)))
        radius = max(1, round(.16 * pitch))
        middle = components[max(0, peak-radius-start):min(end, peak+radius+1)-start]
        anchors = np.unique(middle)
        yy, xx = np.nonzero(np.isin(components, anchors[anchors > 0]))
        if len(xx) < 3:
            continue
        boxes.append((x0+int(xx.min()), y0+start+int(yy.min()),
                      x0+int(xx.max())+1, y0+start+int(yy.max())+1))
    return boxes


def propose(source_path, output, page, zones, pitch, mask_function):
    if not page.strip() or pitch < 3:
        raise ValueError("choose a nonempty page ID and a pitch of at least 3 pixels")
    if output.exists():
        raise ValueError("output directory already exists")
    with Image.open(source_path) as source:
        image = source.convert("L")
    for i, (x0,y0,x1,y1) in enumerate(zones):
        if not (0<=x0<x1<=image.width and 0<=y0<y1<=image.height):
            raise ValueError(f"zone {i+1} is outside source bounds")
        for a,b,c,d in zones[:i]:
            if min(x1,c)>max(x0,a) and min(y1,d)>max(y0,b):
                raise ValueError("zones must have non-overlapping interiors")
    proposals = [boxes_for_zone(image, zone, pitch, mask_function) for zone in zones]
    count = sum(map(len,proposals))
    if not count:
        raise ValueError("no line peaks in the selected zones")
    stage = Path(tempfile.mkdtemp(prefix=".bands-",dir=output.parent))
    try:
        filename = "source" + source_path.suffix.lower()
        shutil.copyfile(source_path, stage/filename)
        with (stage/"pages.csv").open("w",newline="") as f:
            writer=csv.writer(f,lineterminator="\n")
            writer.writerows([("page","split","image"),(page,"review",filename)])
        preview = image.convert("RGB")
        pen = ImageDraw.Draw(preview)
        with (stage/"regions.csv").open("w",newline="") as f:
            writer=csv.writer(f,lineterminator="\n")
            writer.writerow(("page","id","x0","y0","x1","y1","label"))
            for j, boxes in enumerate(proposals,1):
                for n,box in enumerate(boxes,1):
                    writer.writerow((page,f"z{j}-l{n}",*box,""))
                    x0,y0,x1,y1=box
                    pen.rectangle((x0,y0,x1-1,y1-1),outline=(0,109,99),width=1)
        preview.save(stage/"boxes.png")
        info=dict(page=page, pitch=pitch, zones=zones, counts=list(map(len,proposals)),
                  source_sha256=hashlib.sha256((stage/filename).read_bytes()).hexdigest())
        (stage/"proposal.json").write_text(json.dumps(info,indent=2)+"\n")
        stage.rename(output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    print(f"proposed {count} lines in {len(zones)} zones; inspect boxes.png and regions.csv")
