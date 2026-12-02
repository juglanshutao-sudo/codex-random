"""Optional Chromium playback proof for the bundled SVGs.

Run with Python Playwright, Pillow, and Chromium installed.
"""
import argparse
from io import BytesIO
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
ALL_FRAMES = (0, 1.35, 2.62, 4.1, 5.35, 6.75)


def matrices(page, time):
    return page.evaluate(
        """(time) => {
            const root = document.documentElement;
            root.setCurrentTime(time);
            const world = root.getScreenCTM().inverse();
            return Object.fromEntries([...root.querySelectorAll('[id^=shadow-]')].map(g => {
                const m = world.multiply(g.querySelector('polygon').getScreenCTM());
                return [g.id, [m.a, m.b, m.c, m.d, m.e, m.f]];
            }));
        }""", time)


def max_error(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


def depth_ramp(page):
    page.emulate_media(reduced_motion="no-preference")
    page.set_viewport_size({"width": 320, "height": 180})
    page.goto("https://umbra.invalid/depth-stress.svg", wait_until="load")
    page.evaluate("document.documentElement.pauseAnimations()")
    reference = 64 / 5.5
    midpoint = matrices(page, 0.12)["shadow-square"][0]
    probes = [n / 250 for n in range(251)]
    peaks = []
    for t in probes:
        a, b, c, d, e, f = matrices(page, t)["shadow-square"]
        phase = t / .24 if t <= .24 else (1 - t) / .76
        scale = 64 / (1 + 9 * phase)
        error = max(math.hypot(e + a*x + c*y - (160 + scale*x),
                               f + b*x + d*y - (90 + scale*y))
                    for x, y in ((-1,-1), (1,-1), (1,1), (-1,1)))
        peaks.append((error, t))
    peak, at = max(peaks)
    assert abs(midpoint - reference) < 0.02, (midpoint, reference)
    assert peak < 0.51, (peak, at)
    return {"analytic_midpoint_scale": reference,
            "v1_base_grid_midpoint_scale": 35.2,
            "chromium_midpoint_scale": midpoint,
            "midpoint_relative_error_percent": 100 * abs(midpoint-reference) / reference,
            "probes": len(probes), "peak_corner_error_px": peak, "peak_error_at_s": at}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="umbra-chromium-") as tmp, sync_playwright() as playwright:
        stress = subprocess.run([sys.executable, "umbra.py", "render", "examples/depth-stress.json",
                                 "--out", tmp], cwd=ROOT, check=True, text=True, capture_output=True)

        browser = playwright.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
        context = browser.new_context(offline=True, viewport={"width": 1200, "height": 650})
        page = context.new_page()
        urls = {f"https://umbra.invalid/{name}": ROOT / "demo" / name
                for name in ("loop.svg", "contact.svg")}
        urls["https://umbra.invalid/depth-stress.svg"] = Path(tmp) / "loop.svg"
        remote = []
        delivered = []

        def deliver(route):
            path = urls.get(route.request.url)
            if path is None:
                remote.append(route.request.url)
                route.abort()
            else:
                delivered.append(path.name)
                route.fulfill(content_type="image/svg+xml", body=path.read_bytes())

        context.route("**/*", deliver)
        page.goto("https://umbra.invalid/loop.svg", wait_until="load")
        page.evaluate("document.documentElement.pauseAnimations()")
        positions = {t: matrices(page, t) for t in ALL_FRAMES}
        seam = matrices(page, 8)
        seam_error = max(max_error(positions[0][key], seam[key]) for key in seam)
        assert seam_error < 0.0001, seam_error
        left = matrices(page, 7.999)
        right = matrices(page, 8.001)
        near_seam = max(max_error(left[key], right[key]) for key in seam)
        assert near_seam < 0.2, near_seam

        initial = matrices(page, 0)
        first = Image.open(BytesIO(page.screenshot())).convert("RGB")
        matrices(page, 2.62)
        photo = page.screenshot(path=args.output / "crossing-t2.62.png")
        later = Image.open(BytesIO(photo)).convert("RGB")
        pixel_bbox = ImageChops.difference(first, later).getbbox()
        assert pixel_bbox and pixel_bbox[2] - pixel_bbox[0] > 400, pixel_bbox
        assert abs(positions[4.1]["shadow-near-crane"][4] - initial["shadow-near-crane"][4]) > 300

        page.emulate_media(reduced_motion="reduce")
        matrices(page, 4.1)
        reduced = Image.open(BytesIO(page.screenshot())).convert("RGB")

        assert page.locator(".resting").evaluate("(el) => getComputedStyle(el).display") == "inline"
        assert page.locator(".moving").evaluate("(el) => getComputedStyle(el).display") == "none"
        differences = ImageChops.difference(first, reduced)
        red, green, blue = differences.split()
        brightest = ImageChops.lighter(red, ImageChops.lighter(green, blue))
        different_pixels = first.width * first.height - brightest.histogram()[0]
        resting = page.evaluate("""() => {
            const world = document.documentElement.getScreenCTM().inverse();
            return [...document.querySelectorAll('.resting polygon')].map(poly => {
                const m = world.multiply(poly.getScreenCTM());
                return [m.a, m.b, m.c, m.d, m.e, m.f];
            });
        }""")
        resting_error = max(max_error(a, b) for a, b in zip(initial.values(), resting))
        assert len(resting) == len(initial) and resting_error < 0.0001, resting_error
        matrices(page, 8)
        reduced_later = Image.open(BytesIO(page.screenshot())).convert("RGB")
        assert ImageChops.difference(reduced, reduced_later).getbbox() is None

        page.set_viewport_size({"width": 1496, "height": 842})
        page.goto("https://umbra.invalid/contact.svg", wait_until="load")
        page.locator("svg").first.screenshot(path=args.output / "contact.png")
        panels = page.evaluate(
            """() => [...document.documentElement.querySelectorAll(':scope > svg')].map(tile => {
                const world = tile.getScreenCTM().inverse();
                return [...tile.querySelectorAll('g g polygon')].map(poly => {
                    const m = world.multiply(poly.getScreenCTM());
                    return [m.a, m.b, m.c, m.d, m.e, m.f];
                });
            })""")
        assert len(panels) == len(ALL_FRAMES) and all(len(panel) == 2 for panel in panels)
        still_error = max(max_error(matrix, comparison)
                          for t, panel in zip(ALL_FRAMES, panels)
                          for matrix, comparison in zip(positions[t].values(), panel))
        assert still_error < 0.01, still_error
        stress_result = depth_ramp(page)
        stress_result["compiler_diagnostics"] = stress.stdout.splitlines()[-2:]
        assert not remote, remote
        assert delivered == ["loop.svg", "contact.svg", "loop.svg"], delivered
        print(json.dumps({"browser": browser.version, "offline": True, "transport": "standalone SVG documents intercepted locally",
                          "served_local_documents": delivered,
                          "remote_requests": remote,
                          "track_matrices": {t: {name: [round(n, 5) for n in m]
                                                 for name, m in group.items()}
                                             for t, group in positions.items()},
                          "seam_max_matrix_delta": round(seam_error, 8),
                          "seam_delta_plus_minus_1ms": round(near_seam, 8),
                          "contact_vs_animation_max_matrix_delta": round(still_error, 8),
                          "changed_pixel_bbox_t0_to_t2_62": pixel_bbox,
                          "reduced_motion_first_frame_different_pixels": different_pixels,
                          "reduced_motion_stationary": True,
                          "reduced_motion_first_pose_matrix_delta": resting_error,
                          "depth_stress": stress_result}, indent=2))
        context.close()
        browser.close()


if __name__ == "__main__":
    main()
