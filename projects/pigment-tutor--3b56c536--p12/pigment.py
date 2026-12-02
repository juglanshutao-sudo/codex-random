"""The same learner and pixel grid serve the editor and the frozen experiment."""
import base64
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError
from scipy.ndimage import uniform_filter
from scipy.optimize import minimize
from scipy.special import expit

ROOT = Path(__file__).resolve().parent
EDGE = 640
RGB = ["red", "green", "blue"]
TEXTURE = RGB + [f"{f}-r{r}" for r in (1, 4) for f in ("mean-light", "spread-light")] + ["central-edge"]
MODES = {"rgb": RGB, "texture": TEXTURE}
REG = .08
BUILTINS = {
    "museum": ("museum-detail.png", "Textile Design for Stencil"),
    "sprig": ("plate-11.png", "Sprig proof"),
    "tendril": ("plate-23.png", "Tendril proof")
}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def png(image):
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()

def image64(image):
    return "data:image/png;base64," + base64.b64encode(png(image)).decode()

def normalize(raw):
    if len(raw) > 12_000_000:
        raise ValueError("Image exceeds 12 MB.")
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.width * im.height > 20_000_000:
                raise ValueError("Image exceeds 20 megapixels.")
            initial = im.size
            im = ImageOps.exif_transpose(im)
            oriented = im.size
            if im.mode != "RGB":
                rgba = im.convert("RGBA")
                white = Image.new("RGBA", rgba.size, "white")
                white.alpha_composite(rgba)
                im = white.convert("RGB")
            im.thumbnail((EDGE, EDGE), Image.Resampling.LANCZOS)
            im.load()
            return im.copy(), {"source":list(initial), "oriented":list(oriented), "working":list(im.size),
                               "method":"EXIF transpose, white alpha composite, Lanczos fit, no enlargement"}
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Choose a readable raster image.") from exc

def channels(im, mode):
    if mode not in MODES:
        raise ValueError("Unknown feature mode.")
    x = np.asarray(im.convert("RGB"), dtype=np.float64) / 255
    if mode == "rgb":
        return x
    light = x @ [.2126,.7152,.0722]
    ff = [x[...,i] for i in range(3)]
    for r in (1,4):
        mean = uniform_filter(light, 2*r+1, mode="nearest")
        sq = uniform_filter(light**2, 2*r+1, mode="nearest")
        ff.extend([mean, np.sqrt(np.maximum(0, sq-mean**2))])
    pad = np.pad(light, 1, mode="edge")
    ff.append(.5*np.hypot(pad[1:-1,2:]-pad[1:-1,:-2],pad[2:,1:-1]-pad[:-2,1:-1]))
    return np.stack(ff,axis=-1)

def labels(size, strokes):
    if not isinstance(strokes,list) or len(strokes)>400:
        raise ValueError("Expected up to 400 brush strokes per plate.")
    mask = Image.new("L",size,0)
    draw = ImageDraw.Draw(mask)
    for s in strokes:
        if not isinstance(s,dict) or s.get("label") not in ("pigment","paper"):
            raise ValueError("Each stroke needs a pigment or paper label.")
        pts,r=s.get("points"),s.get("radius")
        if type(r) != int or not 1<=r<=24 or not isinstance(pts,list) or not 1<=len(pts)<=4096:
            raise ValueError("Invalid brush radius or empty/oversize stroke.")
        xy=[]
        for pt in pts:
            if (not isinstance(pt,(list,tuple)) or len(pt)!=2 or any(type(v)!=int for v in pt)
                    or not(0<=pt[0]<size[0] and 0<=pt[1]<size[1])):
                raise ValueError("Stroke coordinates fall outside the working raster.")
            xy.append(tuple(pt))
        value = 2 if s["label"]=="pigment" else 1
        if len(xy)>1:
            draw.line(xy,fill=value,width=2*r+1)
        for x,y in xy:
            draw.ellipse((x-r,y-r,x+r,y+r),fill=value)
    return np.asarray(mask)

def fit(plates, mode, revision=1):
    if mode not in MODES or type(revision)!=int or not 1<=revision<=1000000:
        raise ValueError("Invalid feature mode or revision.")
    samples, outcomes, provenance = [],[],[]
    for key,im,strokes in plates:
        mask=labels(im.size,strokes)
        if not mask.any():
            continue
        samples.append(channels(im,mode)[mask>0])
        outcomes.append(mask[mask>0]==2)
        provenance.append({"id":key,"size":list(im.size),"pixels_sha256":sha(im.tobytes()),
                           "strokes":strokes,"counts":[int((mask==i).sum()) for i in (1,2)]})
    if not samples:
        raise ValueError("Paint paper and pigment examples before fitting.")
    x=np.vstack(samples)
    y=np.concatenate(outcomes).astype(float)
    counts=np.bincount(y.astype(int),minlength=2)
    if min(counts)==0:
        raise ValueError("Both paper and pigment need at least one labeled pixel.")
    mean, scale=x.mean(0), x.std(0).clip(1e-5)
    x=(x-mean)/scale
    mass=.5/counts[y.astype(int)]
    def objective(w):
        z=x@w[:-1]+w[-1]
        residual=mass*(expit(z)-y)
        return (mass@(np.logaddexp(0,z)-y*z)+REG/2*(w[:-1]@w[:-1]),
                np.r_[x.T@residual+REG*w[:-1],residual.sum()])
    res=minimize(objective,np.zeros(x.shape[1]+1),jac=True,method="L-BFGS-B",
                 options={"ftol":1e-13,"gtol":1e-9,"maxiter":200})
    if not res.success:
        raise ValueError("Fit did not converge.")
    return {"schema":1,"revision":revision,"mode":mode,"features":MODES[mode],
            "mean":mean.tolist(),"scale":scale.tolist(),"weights":res.x.tolist(),
            "l2":REG,"sources":provenance,"counts":counts.tolist()}

def validate_model(m):
    if not isinstance(m,dict) or m.get("schema")!=1 or m.get("mode") not in MODES:
        raise ValueError("Unsupported model.")
    n=len(MODES[m["mode"]])
    if m.get("features")!=MODES[m["mode"]] or type(m.get("revision"))!=int or not 1<=m["revision"]<=1000000:
        raise ValueError("Invalid model schema.")
    for k,l in (("mean",n),("scale",n),("weights",n+1)):
        v=m.get(k)
        if (not isinstance(v,list) or len(v)!=l
            or any(type(i) not in (int,float) or not math.isfinite(i) or abs(i)>1e7 for i in v)):
            raise ValueError("Invalid fitted coefficients.")
    if min(m["scale"])<=0:
        raise ValueError("Normalization scale must be positive.")

def scores(im,m):
    validate_model(m)
    x=(channels(im,m["mode"])-m["mean"])/m["scale"]
    return expit(x@np.asarray(m["weights"][:-1])+m["weights"][-1])

def validate_threshold(t):
    if type(t) not in (int,float) or not 0<=t<=1:
        raise ValueError("Threshold must be between zero and one.")

def score16(s):
    return Image.fromarray(np.rint(s*65535).astype(np.uint16))

def mask_image(s,t):
    validate_threshold(t)
    return Image.fromarray((s>=t).astype("uint8")*255)

def annotated(im,strokes):
    mask=labels(im.size,strokes)
    pixels=np.array(im)
    pixels[mask==1]=[36,181,181]
    pixels[mask==2]=[236,91,48]
    return Image.fromarray(pixels)

def library(key):
    if key not in BUILTINS:
        raise ValueError("Unknown plate.")
    with Image.open(ROOT/"assets"/BUILTINS[key][0]) as im:
        return im.convert("RGB")

def uncertain_regions(score, painted, tile=24):
    """Rank unannotated tiles by mean margin uncertainty; focus the closest call within each."""
    height,width=score.shape
    uncertainty=1-np.abs(2*score-1)
    regions=[]
    for top in range(0,height,tile):
        for left in range(0,width,tile):
            right,bottom=min(left+tile,width),min(top+tile,height)
            if np.any(painted[top:bottom,left:right]):
                continue
            patch=uncertainty[top:bottom,left:right]
            row,col=np.unravel_index(np.argmax(patch),patch.shape)
            if patch[row,col]<.70:
                continue
            x,y=left+int(col),top+int(row)
            regions.append({"bounds":[left,top,right,bottom],"point":[x,y],
                            "mean_uncertainty":float(patch.mean()),"score":float(score[y,x])})
    return sorted(regions,key=lambda r:-r["mean_uncertainty"])
