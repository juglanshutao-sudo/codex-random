"""Measure perforation pitch along each edge of one uncropped stamp."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage, signal
from calibration import reference_receipt, period_bounds


class ScanError(ValueError):
    pass


def paper_mask(rgb):
    """Estimate background from the outside rim, then isolate the paper component."""
    height, width = rgb.shape[:2]
    if min(width, height) < 64:
        raise ScanError("scan is too small for four edges")
    rim = np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]))
    background = np.median(rim, axis=0).astype(np.int16)
    spread = np.max(abs(rim.astype(np.int16) - background), axis=1)
    threshold = max(22, float(np.percentile(spread, 95)) + 9)
    if threshold > 85:
        raise ScanError("uneven background or cropped scan; leave a plain margin on every side")
    distance = np.max(abs(rgb.astype(np.int16) - background), axis=2)
    labels, count = ndimage.label(distance > threshold)
    if not count:
        raise ScanError("no paper separated from the background")
    sizes = np.bincount(labels.ravel())[1:]
    size = np.max(sizes)
    if size < width * height * .025 or np.count_nonzero(sizes > size * .27) > 1:
        raise ScanError("expected one stamp with a visible paper rim")
    mask = ndimage.binary_fill_holes(labels == 1 + np.argmax(sizes))
    ys, xs = np.nonzero(mask)
    box = [int(xs.min()), int(ys.min()), int(xs.max())+1, int(ys.max())+1]
    if min(box[0], box[1], width-box[2], height-box[3]) < 2:
        raise ScanError("paper touches the scan boundary; leave a background margin")
    return mask, box, [int(x) for x in background], threshold


def grid_fit(peaks, min_pitch, max_pitch, extent):
    """Propose intervals from nearby observations; refit unique inlier grid indices."""
    if not 6 <= len(peaks) <= 240:
        return None
    candidates = set()
    for lag in (1, 2, 3):
        for delta in peaks[lag:] - peaks[:-lag]:
            for steps in range(1, 6):
                gap = float(delta)/steps
                if min_pitch <= gap <= max_pitch:
                    candidates.add(round(gap, 1))
    best = None
    for pitch in sorted(candidates):
        for origin in peaks[::max(1, len(peaks)//14)]:
            indices = np.rint((peaks-origin)/pitch).astype(int)
            residual = np.abs(peaks - origin - indices*pitch)
            tolerance = max(1.5, pitch * .12)
            valid = np.flatnonzero(residual <= tolerance)
            if len(valid) < 6:
                continue
            # A ragged notch can give two maxima. Count one observation per grid cell.
            order = valid[np.argsort(residual[valid], kind="stable")]
            _, unique = np.unique(indices[order], return_index=True)
            selected = np.sort(order[unique])
            if len(selected) < 6:
                continue
            k = indices[selected]
            fill = len(k) / (k[-1]-k[0]+1)
            span = (peaks[selected[-1]]-peaks[selected[0]]) / extent
            if fill < .68 or span < .53 or len(selected)/len(peaks) < .67:
                continue
            fitted, phase = np.polyfit(k, peaks[selected], 1)
            errors = peaks[selected] - (phase + fitted*k)
            rms = float(np.sqrt(np.mean(errors**2)))
            if not min_pitch <= fitted <= max_pitch or rms > max(1.1, .065*fitted):
                continue
            score = (len(selected), round(float(fill), 3), -rms)
            if best is None or score > best[0]:
                best = (score, float(fitted), selected, k-k[0], rms)
    return best


def read_edge(mask, box, side, cal):
    x0, y0, x1, y1 = box
    strip = mask[y0:y1, x0:x1]
    horizontal = side in ("top", "bottom")
    plane = strip if horizontal else strip.T
    reverse = side in ("bottom", "right")
    depths = (plane[::-1] if reverse else plane).argmax(axis=0)
    length = len(depths)
    # Profiles are sampled inwards, so the deepest point of a notch is a maximum.
    dpi = cal["dpi_x"] if horizontal else cal["dpi_y"]
    min_pitch, max_pitch = 20*dpi/25.4/24, 20*dpi/25.4/5
    trim = max(4, int(.047*length))
    profile = depths[trim:length-trim]
    smoothed = ndimage.gaussian_filter1d(profile.astype(float), max(.8, length*.0026))
    peaks, _ = signal.find_peaks(smoothed, prominence=max(2.4, length*.0058),
                                 distance=max(2, int(length*.019)))
    peaks = peaks + trim

    def point(i):
        inward = int(depths[i])
        if horizontal:
            return [x0+int(i), y1-1-inward if reverse else y0+inward]
        return [x1-1-inward if reverse else x0+inward, y0+int(i)]

    result = {"status": "insufficient", "observations": [point(i) for i in peaks]}
    fit = grid_fit(peaks, min_pitch, max_pitch, len(profile))
    if fit is None:
        result['reason'] = "too few distinct notches or no sufficiently regular, dense lattice"
        return result
    _, pitch, selected, slots, rms = fit
    # Measure along the sloped edge, not only along its projection onto the scan axis.
    slope = float(np.polyfit(peaks[selected], depths[peaks[selected]], 1)[0])
    along_dpi = dpi
    across_dpi = cal["dpi_y"] if horizontal else cal["dpi_x"]
    if abs(slope)*along_dpi/across_dpi > .12:
        result['reason'] = "stamp axis exceeds the supported alignment angle"
        return result
    dx,dy = (pitch,pitch*slope) if horizontal else (pitch*slope,pitch)
    physical_pitch = 25.4*math.hypot(dx/cal["dpi_x"],dy/cal["dpi_y"])
    pitch = math.hypot(dx,dy)
    tips = []
    for a, b, j, k in zip(selected, selected[1:], slots, slots[1:]):
        if k != j + 1:
            continue
        left, right = int(peaks[a]), int(peaks[b])
        # Choose the middle of the outer shelf; torn tips can have a single sharp extremum.
        margin = max(1, round(.14*(right-left)))
        start, stop = left + margin, right - margin + 1
        shelf = depths[start:stop]
        outer = np.flatnonzero(shelf <= shelf.min() + 1) + start
        middle = (left + right)/2
        tip = outer[np.argmin(abs(outer-middle))]
        tips.append({"between_slots":[int(j),int(k)], "xy":point(tip)})
    used = set(selected.tolist())
    observed_slots = set(slots.tolist())
    if cal["method"]=="axis_references":
        result["gauge_range_scale_only"]=[round(v,5) for v in period_bounds(dx,dy,cal)]
    result.update(status="measured", gauge=round(20/physical_pitch,4), pitch_mm=round(physical_pitch,6),
                  pitch_px=round(pitch, 4), fit_rms_px=round(rms, 3),
                  tips=tips, used=[{"slot": int(k), "xy": point(peaks[j])} for j,k in zip(selected,slots)],
                  unused=[point(p) for j,p in enumerate(peaks) if j not in used],
                  missing_internal_slots=[k for k in range(int(slots[-1])+1) if k not in observed_slots])
    return result


def measure(image, dpi=None, source_note=None, reference=None):
    if reference is None:
        if dpi is None or not math.isfinite(dpi) or not 100 <= dpi <= 2400:
            raise ScanError("dpi must be between 100 and 2400")
        calibration = {"method":"supplied_dpi", "source":source_note or "user-supplied resolution",
                       "dpi_x":dpi, "dpi_y":dpi, "assumptions":["square pixels", "no resampling after acquisition"],
                       "scale_verification":"no physical reference measured"}
    else:
        if dpi is not None:
            raise ScanError("choose one calibration method")
        calibration=reference_receipt(reference,image.size)
    calibration["embedded_dpi"]=list(image.info["dpi"]) if "dpi" in image.info else None
    calibration["jfif_density_unit"]=image.info.get("jfif_unit")
    if image.width*image.height > 16_000_000:
        raise ScanError("crop the scan to a single stamp below 16 megapixels")
    if image.mode in ("RGBA", "LA") or "transparency" in image.info:
        raise ScanError("flatten transparent scans onto a solid background first")
    mask, box, background, cutoff = paper_mask(np.asarray(image.convert("RGB")))
    edges = {side: read_edge(mask, box, side, calibration) for side in ("top","bottom","left","right")}
    axes = {}
    for axis, sides in (("horizontal",("top","bottom")), ("vertical",("left","right"))):
        values = [edges[s]["gauge"] for s in sides if edges[s]["status"] == "measured"]
        if len(values) != 2:
            axes[axis] = {"status": "insufficient"}
        elif abs(values[0]-values[1]) > .35:
            axes[axis] = {"status": "opposing_edges_disagree"}
        else:
            axes[axis] = {"status":"opposing_edges_agree", "gauge":round(sum(values)/2,3)}
    return {"dpi":dpi, "calibration":calibration, "size_px":list(image.size), "box_xyxy_exclusive":box,
            "background_rgb":background, "background_threshold":round(cutoff,2),
            "edges":edges, "axes":axes}


def plate(image, report):
    frame = image.convert("RGB")
    draw = ImageDraw.Draw(frame)
    cal=report["calibration"]
    radius = max(2, round(min(cal["dpi_x"],cal["dpi_y"])/175))
    for edge in report['edges'].values():
        excluded = edge['unused'] if edge['status'] == 'measured' else edge['observations']
        for x,y in excluded:
            draw.line((x-radius,y-radius,x+radius,y+radius), fill="#ffad23", width=2)
            draw.line((x-radius,y+radius,x+radius,y-radius), fill="#ffad23", width=2)
        for tip in edge.get('tips',[]):
            x,y = tip['xy']
            draw.ellipse((x-1,y-1,x+1,y+1),fill="#f977fc",outline="#6a196a")
        for row in edge.get('used',[]):
            x,y = row['xy']
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),outline="#003c3b",width=3)
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),outline="#13eed1",width=1)
    if cal["method"] == "axis_references":
        for axis, entry in cal["references"].items():
            color = "#1755c7" if axis == "x" else "#bb4131"
            points = [tuple(entry[k]) for k in ("start_px","end_px")]
            draw.line(points, fill=color,width=2)
            for x,y in points:
                draw.rectangle((x-2,y-2,x+2,y+2),fill=color)
    scale = min(1.5, 1000/max(frame.size))
    paper = frame.resize((round(frame.width*scale), round(frame.height*scale)), Image.Resampling.LANCZOS)
    w,h = max(570,paper.width+32),paper.height+177
    out = Image.new("RGB",(w,h),"#f3f0e8")
    out.paste(paper,((w-paper.width)//2,97))
    pen=ImageDraw.Draw(out)
    pen.text((16,10),"PERFORATION MEASUREMENT",fill="#17413d",font_size=20)
    pen.text((16,33),"Notch: cyan ring    Tooth tip: violet dot    Excluded: amber x",fill="#283c38",font_size=12)
    description = cal["scale_verification"]
    pen.text((16,51),f"Scale: {cal['dpi_x']:.2f} x {cal['dpi_y']:.2f} dpi | {description}",fill="#6e4f36",font_size=12)
    legend = ("X reference: blue | Y reference: coral | " if cal["method"] == "axis_references" else "")
    pen.text((16,69),legend+"Opposite-edge agreement compares geometry only.",fill="#283c38",font_size=12)
    for offset,side in enumerate(report['edges']):
        e=report['edges'][side]
        reading=f"{e['gauge']:.2f} / 20 mm   {e['pitch_px']:.2f} px/pitch" if e['status']=='measured' else "insufficient evidence"
        pen.text((16+(offset//2)*(w//2),h-67+(offset%2)*23),f"{side.title()}   {reading}",fill="#17413d",font_size=13)
    return out


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("scan",type=Path)
    scales=cli.add_mutually_exclusive_group(required=True)
    scales.add_argument("--dpi",type=float,help="original optical scan resolution, square pixels")
    scales.add_argument("--reference",type=Path,help="JSON with x and y pixel endpoints and known lengths in mm")
    cli.add_argument("--scale-note",help="origin of the resolution, recorded in the receipt")
    cli.add_argument("--out",required=True,type=Path,help="directory for report.json and proof.png")
    args=cli.parse_args()
    try:
        digest=hashlib.sha256(args.scan.read_bytes()).hexdigest()
        reference=None
        if args.reference:
            if args.scale_note:
                raise ScanError("set source inside reference JSON when using --reference")
            reference=json.loads(args.reference.read_text(encoding="utf-8"))
            if not isinstance(reference,dict):
                raise ScanError("reference must be a JSON object")
            if "sha256" in reference and reference["sha256"] != digest:
                raise ScanError("reference sha256 does not match this scan")
        with Image.open(args.scan) as im:
            report=measure(im,args.dpi,args.scale_note,reference)
            report["source_sha256"]=digest
            proof=plate(im,report)
        args.out.mkdir(parents=True,exist_ok=True)
        proof.save(args.out/'proof.png')
        (args.out/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    except (OSError,ValueError,Image.DecompressionBombError) as err:
        cli.exit(2,f"measurement failed: {err}\n")
    for side,edge in report["edges"].items():
        if edge["status"] == "measured":
            print(f"{side} {edge['gauge']:.4f} / 20 mm   {edge['pitch_px']:.4f} px/pitch")
        else:
            print(side, edge["status"])
    for axis,result in report["axes"].items():
        print(axis, result["status"], result.get("gauge",""))


if __name__=="__main__":
    main()
