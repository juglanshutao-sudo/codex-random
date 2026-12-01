"""Render actual WebVTT via HTMLTrackElement, compare native cue-on / cue-off pixels."""
import argparse
import base64
import importlib.metadata
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright


def film(path, duration, draws=""):
    source = f"color=c=0x596875:s=640x360:r=10:d={duration}"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
                    "-i", source, *(["-vf", draws] if draws else []), "-threads", "1",
                    "-c:v", "libvpx", "-b:v", "90k", str(path)], check=True)


def measure(vtt, movie, times, destination, width=640, height=360):
    destination.mkdir(parents=True, exist_ok=True)
    encoded = base64.b64encode(movie.read_bytes()).decode()
    with sync_playwright() as pw:
        binary = os.getenv("CHROMIUM") or shutil.which("chromium")
        browser = pw.chromium.launch(executable_path=binary, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.set_content(f"<style>*{{margin:0}}video{{display:block;width:100vw;height:100vh}}</style>"
                         f"<video muted playsinline preload=auto src='data:video/webm;base64,{encoded}'></video>")
        page.evaluate("""vtt => new Promise((resolve,reject) => {
            const video = document.querySelector('video'), track = document.createElement('track');
            track.kind='captions'; track.label='Measured captions'; track.srclang='en';
            track.default = true; track.onload=resolve; track.onerror=()=>reject(Error('track load'));
            track.src=URL.createObjectURL(new Blob([vtt],{type:'text/vtt'}));
            video.appendChild(track); track.track.mode='showing';
        })""", vtt)
        page.wait_for_function("document.querySelector('video').readyState >= 2")
        results = []
        for number, when in enumerate(times, 1):
            page.evaluate("""t => new Promise(resolve => {
                const v=document.querySelector('video'); v.addEventListener('seeked',resolve,{once:true});
                v.currentTime=t;
            })""", when)
            page.evaluate("document.querySelector('track').track.mode='showing'")
            page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            cue_ids = page.evaluate("Array.from(document.querySelector('track').track.activeCues||[], c=>c.id)")
            png = page.screenshot()
            name = f"native-{number:02}.png"
            (destination / name).write_bytes(png)
            page.evaluate("document.querySelector('track').track.mode='hidden'")
            page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            baseline = page.screenshot()
            diff = ImageChops.difference(Image.open(io.BytesIO(png)).convert("RGB"),
                                         Image.open(io.BytesIO(baseline)).convert("RGB"))
            results.append({"seconds": when, "active_ids": cue_ids, "painted_bbox_px": diff.getbbox(),
                            "screenshot": name})
            split = height // 2
            bands = {}
            for band, (top, bottom) in {"upper": (0, split), "lower": (split, height)}.items():
                extent = diff.crop((0, top, width, bottom)).getbbox()
                if extent:
                    bands[band] = [extent[0], extent[1] + top, extent[2], extent[3] + top]
            results[-1]["painted_bands_px"] = bands
        version = browser.version
        browser.close()
    return {"renderer": f"Chromium {version}", "viewport": [width, height], "device_scale_factor": 1,
            "playwright": importlib.metadata.version("playwright"), "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="clearance-probe-") as temporary:
        media = Path(temporary) / "plate.webm"
        film(media, 8)
        vtt = """WEBVTT

upper
00:00.000 --> 00:02.000 line:8% position:50% size:80% align:center
Calibration text

lower
00:02.000 --> 00:04.000 line:78% position:50% size:80% align:center
Calibration text

stacked
00:04.000 --> 00:07.000 line:78% position:50% size:80% align:center
Calibration text
Second explicit line
Third explicit line
"""
        result = measure(vtt, media, [1, 3, 5], args.destination)
        (args.destination / "input.vtt").write_text(vtt)
        (args.destination / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
