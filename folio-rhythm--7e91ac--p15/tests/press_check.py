"""Independently inspect rendered silhouettes, half-pitch and joins of 21 units."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from frieze import read_motif, strip

# V: any cross mirror offset, H: centered spine, G: half glide,
# R: any half-turn center, T/2: a smaller repeat in the chosen units.
EXPECTED = {
    "p1":"-----", "p11g":"--G--", "p1m1":"V----", "p11m":"-H---",
    "p2":"---R-", "p2mg":"V-GR-", "p2mm":"VH-R-",
}

def best_error(a,b):
    # Search every cyclic horizontal alignment independently of compiler phase.
    left = np.fft.rfft(a,axis=1)
    right = np.fft.rfft(b,axis=1)
    overlap = np.fft.irfft((left*right.conj()).sum(axis=0),n=a.shape[1])
    return (a.sum()+b.sum()-2*overlap.max())/(2*a.sum())

def check(folder=ROOT/"evidence/orchard"):
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        env = dict(os.environ,XDG_CONFIG_HOME=str(work/"config"),XDG_CACHE_HOME=str(work/"cache"))
        def render(svg,width,name):
            png = work/f"{name}.png"
            subprocess.run(["inkscape",str(svg),f"--export-width={width}",f"--export-filename={png}"],
                           env=env,check=True,capture_output=True)
            with Image.open(png) as im:
                return np.asarray(im.convert("RGBA"))[:,:,3] >= 128
        print("motif group   silhouette V/H/G/R/T½     joined XOR/ink")
        for src in sorted((ROOT/"motifs").glob("*.svg")):
            motif = read_motif(src)
            for key,expected in EXPECTED.items():
                a = render(folder/src.stem/"units"/f"{key}.svg",400,"unit")
                def error(b):
                    return np.logical_xor(a,b).sum()/(2*a.sum())
                scores = [best_error(a,a[:,::-1]),error(a[::-1]),
                          error(np.roll(a[::-1],200,axis=1)),best_error(a,a[::-1,::-1]),
                          error(np.roll(a,200,axis=1))]
                signature = "".join(c if n<.014 else "-" for c,n in zip("VHGRT",scores))
                whole_svg=work/"whole.svg"
                whole_svg.write_text(strip(motif,key,22,66),encoding="utf-8")
                whole=render(whole_svg,1200,"whole")
                tiled=np.tile(a,(1,3))
                join_error=np.logical_xor(tiled,whole).sum()/whole.sum()
                print(f"{src.stem:6} {key:5}   {signature:5}                {join_error:.6f}")
                if signature!=expected or join_error>.001:
                    raise AssertionError((src.stem,key,expected,scores,join_error))

if __name__ == "__main__":
    check()
