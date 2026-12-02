"""Exercise the CLI, reopen its files, and compare each pixel to two independent decoders."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

HERE = Path(__file__).resolve().parent


def rgb_and_alpha(source, bundle):
    subprocess.run([sys.executable, HERE/"plate.py", source, bundle], check=True,
                   stdout=subprocess.DEVNULL)
    with Image.open(bundle/"color.ppm") as image:
        size = image.size
        rgb = image.convert("RGB").tobytes()
    with Image.open(bundle/"opaque.pbm") as image:
        alpha = bytes(255-v for v in image.convert("L").tobytes())
    return size, rgb, alpha


def mismatch(actual, expected, stride):
    if len(actual) != len(expected):
        raise ValueError(f"length mismatch: {len(actual)} vs {len(expected)}")
    return sum(actual[i:i+stride]!=expected[i:i+stride] for i in range(0,len(actual),stride))


def check(source, work, tools):
    size,rgb,alpha = rgb_and_alpha(source, work/"export")
    result = dict(input=source.name.lstrip("."), bytes=source.stat().st_size,
                  sha256=hashlib.sha256(source.read_bytes()).hexdigest(), size=size,
                  opaque=alpha.count(255), checks={})
    if "ffmpeg" in tools:
        raw = subprocess.check_output(["ffmpeg","-v","error","-i",source,"-frames:v","1",
                                      "-f","rawvideo","-pix_fmt","rgba","-"])
        with Image.frombytes("RGBA",size,raw) as im:
            result["checks"]["ffmpeg"] = dict(
                rgb_mismatches=mismatch(im.convert("RGB").tobytes(),rgb,3),
                alpha_mismatches=mismatch(im.getchannel("A").tobytes(),alpha,1))
    if "ilbmtoppm" in tools:
        mask = work/"netpbm.pbm"
        cmd = subprocess.run(["ilbmtoppm","-maskfile",mask,source],check=True,capture_output=True)
        with Image.open(io.BytesIO(cmd.stdout)) as im:
            expected_rgb = im.convert("RGB").tobytes()
        if mask.exists():
            with Image.open(mask) as im:
                expected_alpha = bytes(255-v for v in im.convert("L").tobytes())
        else:
            expected_alpha = bytes([255])*len(alpha)
        result["checks"]["ilbmtoppm"] = dict(rgb_mismatches=mismatch(expected_rgb,rgb,3),
                                               alpha_mismatches=mismatch(expected_alpha,alpha,1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources",type=Path,nargs="*")
    parser.add_argument("--require-both",action="store_true",help="fail unless both reference tools run")
    args = parser.parse_args()
    refs = [name for name in ("ffmpeg","ilbmtoppm") if shutil.which(name)]
    if not refs or args.require_both and len(refs)!=2:
        parser.error("install requested external reference tools and place them on PATH")
    sources = args.sources or sorted((HERE/"examples").glob("*.ilbm"))
    records = []
    for source in sources:
        with tempfile.TemporaryDirectory() as tmp:
            records.append(check(source,Path(tmp),refs))
    versions = {}
    for name in refs:
        opt = "-version" if name=="ffmpeg" else "--version"
        proc = subprocess.run([name,opt],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
        versions[name] = proc.stdout.decode().splitlines()[0]
    print(json.dumps(dict(tools=versions, inputs=records),indent=2))
    return int(any(count for row in records for ref in row["checks"].values() for count in ref.values()))


if __name__=="__main__":
    sys.exit(main())
