"""Calibrate a flat lithophane and predict its transmitted image from the exported STL."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageOps

from calibration import Calibration
from inspect_stl import inspect
from mesh import write_plate


def srgb_decode(values):
    return np.where(values <= 0.04045, values / 12.92, ((values + 0.055) / 1.055) ** 2.4)


def gray_png(light, path):
    light = np.clip(light, 0, 1)
    encoded = np.where(light <= 0.0031308, 12.92*light, 1.055*light**(1/2.4)-0.055)
    Image.fromarray(np.rint(encoded*255).astype("uint8")).save(path)


def read_image(path, samples):
    with Image.open(path) as im:
        if im.width*im.height > 16000000:
            raise ValueError("image exceeds 16 megapixels")
        if im.mode not in ("L","RGB") or im.info.get("icc_profile"):
            raise ValueError("use an untagged 8-bit grayscale or sRGB RGB image")
        im = ImageOps.exif_transpose(im)
        width,height = im.size
        if min(width,height) < 2:
            raise ValueError("image needs at least two rows and columns")
        pixels = srgb_decode(np.array(im,dtype=np.float32)/255)
        if pixels.ndim == 3:
            pixels = pixels @ np.array([0.2126,0.7152,0.0722],dtype=np.float32)
        ratio = min(1, samples / max(width,height))
        size = tuple(max(2,round(n*ratio)) for n in (width,height))
        # Resize linear light, avoiding a gamma-space average at sharp boundaries.
        pixels = np.array(Image.fromarray(pixels).resize(size,Image.Resampling.BOX))
    return pixels.astype(float), (width,height)


def from_view(data, view):
    result = np.flipud(data)
    return np.fliplr(result) if view == "flat" else result


def rendered_height(grid, width_mm, height_mm):
    # Orthographic sample of the STL's two planar faces in each relief cell.
    n,m = grid.shape
    w = max(2, round(512 * width_mm / max(width_mm, height_mm)))
    h = max(2, round(512 * height_mm / max(width_mm, height_mm)))
    y,x = np.meshgrid(np.linspace(0,n-1,h),np.linspace(0,m-1,w),indexing="ij")
    j = np.minimum(x.astype(int),m-2)
    i = np.minimum(y.astype(int),n-2)
    u, v = x-j, y-i
    a,b,c,d = grid[i,j],grid[i,j+1],grid[i+1,j+1],grid[i+1,j]
    return np.where(u>=v, (1-u)*a+(u-v)*b+v*c, (1-v)*a+u*c+(v-u)*d)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(args, out):
    if not (0.01 <= args.width <= 2000 and 2 <= args.samples <= 150 and 0 <= args.layer <= 100):
        raise ValueError("width 0.01–2000 mm, samples 2–150, layer 0–100 mm")
    cal = Calibration(args.cal)
    source, (w,h) = read_image(args.image,args.samples)
    if args.width*h/w > 2000:
        raise ValueError("panel height exceeds 2000 mm")
    low,high = cal.trans[-1], cal.trans[0]
    target = (low + (high-low)*source) if args.tone == "fit" else source
    limited = np.clip(target,low,high)
    requested = cal.thickness(limited)
    height = requested
    if args.layer:
        lower = np.ceil(cal.mm[0]/args.layer-1e-10)
        upper = np.floor(cal.mm[-1]/args.layer+1e-10)
        if upper < lower or upper > 1e9:
            raise ValueError("unusable layer pitch for measured thickness interval")
        height = np.clip(np.floor(requested/args.layer+0.5),lower,upper)*args.layer
    model = out/"plate.stl"
    write_plate(model, from_view(height,args.view), args.width, args.width*h/w)
    geo, actual, _ = inspect(model)
    viewed = from_view(actual,args.view)
    transmitted = cal.forward(viewed)
    abs_error = np.abs(transmitted-target)
    surface = rendered_height(actual, geo["width_mm"], geo["height_mm"])
    full = from_view(cal.forward(surface), args.view)
    # Compare the printed surface against the original image at preview resolution,
    # so reducing the mesh density cannot make the lost detail disappear from the metric.
    reference, _ = read_image(args.image, 512)
    reference = np.asarray(Image.fromarray(reference.astype("float32")).resize(
        (full.shape[1], full.shape[0]), Image.Resampling.BILINEAR))
    reference = low + (high - low)*reference if args.tone == "fit" else reference
    spatial_error = np.abs(full-reference)
    gray_png(spatial_error, out/"spatial-error.png")
    gray_png(full, out/"transmission.png")
    gray_png((full-low)/(high-low),out/"contrast.png")
    # Geometric shading from reconstructed top heights. This describes the relief face.
    dy,dx = np.gradient(surface,geo["height_mm"]/(len(surface)-1),
                        geo["width_mm"]/(surface.shape[1]-1))
    shade = np.clip((0.45+0.55*(0.65*dx-0.25*dy+0.72)/np.sqrt(1+dx*dx+dy*dy)),0,1)
    gray_png(np.flipud(shade),out/"relief-light.png")
    result = {"source_image_sha256":digest(args.image),"calibration_sha256":digest(args.cal),
              "stl_sha256":digest(model),"image_width_height": [w,h],
              "mode":args.tone,"view":args.view,"layer_mm":args.layer,
              "preview_width_height":[full.shape[1], full.shape[0]],
              "preview_mae_pp":float(100*spatial_error.mean()),
              "preview_p95_pp":float(100*np.quantile(spatial_error, .95)),
              "geometry":geo,"calibration":cal.description(),
              "held_out_interior_step_errors":cal.leave_one_out(),
              "vertices_below_dark_limit":int(np.sum(target<low)),
              "vertices_above_bright_limit":int(np.sum(target>high)),
              "mae_clipping_pp":float(100*np.abs(limited-target).mean()),
              "mae_layer_and_STL_pp":float(100*np.abs(transmitted-limited).mean()),
              "mae_total_pp":float(100*abs_error.mean()),
              "worst_total_pp":float(100*abs_error.max()),
              "max_stl_roundtrip_mm":float(np.abs(viewed-height).max())}
    (out/"report.json").write_text(json.dumps(result,indent=2)+"\n")


def wedge(out,steps):
    if not 2 <= len(steps) <= 16 or not all(0.001<=x<=100 for x in steps) or any(
            b<=a for a,b in zip(steps,steps[1:])):
        raise ValueError("supply 2–16 strictly increasing positive steps between .001 and 100 mm")
    # Each plateau has an 8 mm central flat. A 1 mm ramp joins neighboring plateaus.
    line = np.repeat(np.array(steps),9)
    model = out/"wedge.stl"
    write_plate(model,np.vstack([line,line]),len(line)-1,14.0)
    inspect(model)
    (out/"readings-template.csv").write_text(
        "thickness_mm,signal,dark,open,center_x_mm,center_y_mm\n"+
        "".join(f"{v},,,,{9*i+4},7\n" for i,v in enumerate(steps)))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    commands=p.add_subparsers(dest="cmd",required=True)
    make=commands.add_parser("build",help="make a plate and reopen it for transmission prediction")
    make.add_argument("image",type=Path)
    make.add_argument("cal",type=Path)
    make.add_argument("out",type=Path,help="new output directory")
    make.add_argument("--width",type=float,default=70,help="millimetres")
    make.add_argument("--samples",type=int,default=96,help="longest grid dimension, 2–150")
    make.add_argument("--tone",choices=["fit","absolute"],default="fit")
    make.add_argument("--view",choices=["flat","relief"],default="flat")
    make.add_argument("--layer",type=float,default=.1,help="flat-build thickness increment, 0 for continuous")
    strip=commands.add_parser("wedge",help="make flat plateaus and a meter worksheet")
    strip.add_argument("out",type=Path)
    strip.add_argument("--steps",nargs="+",type=float,default=[1,1.5,2,2.5,3,3.5,4])
    args=p.parse_args()
    try:
        if args.out.exists():
            raise ValueError("output already exists; choose a fresh directory")
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            work=Path(tmp)/"result"
            work.mkdir()
            if args.cmd=="build":
                build(args,work)
            else:
                wedge(work,args.steps)
            work.rename(args.out)
        print(args.out)
    except (OSError,ValueError,Image.DecompressionBombError) as exc:
        p.exit(2,f"relief: {exc}\n")


if __name__ == "__main__":
    main()
