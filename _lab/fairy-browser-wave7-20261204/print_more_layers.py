"""Independently check five-layer, 32-frame real Chromium print pagination."""
from collections import Counter
from contextlib import contextmanager
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
from urllib.parse import urlsplit

import fitz
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright


@contextmanager
def serve(root):
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=root)) as server:
        t = Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            t.join()


def create_fixture(PROJ, scratch):
    shot, take = scratch / "shot", scratch / "take"
    shutil.copytree(PROJ / "demo", shot)
    config_path = shot / "shot.json"
    config = json.loads(config_path.read_text())
    config["title"] = "Exposure Ledger QA"
    config["layers"].append("topqa")
    config_path.write_text(json.dumps(config))
    for name, color, shape in [
        ("fifth", (255, 30, 230, 255), (20, 20, 185, 115)),
        ("finalextra", (35, 237, 255, 255), (260, 125, 405, 225))
    ]:
        img = Image.new("RGBA", tuple(config["size"]))
        ImageDraw.Draw(img).rectangle(shape, fill=color)
        img.save(shot / "cels" / (name + ".png"))
    path = shot / "sheet.csv"
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    rows[0].insert(-1, "topqa")
    for i, row in enumerate(rows[1:], 1):
        row.insert(-1, {1: "fifth", 9: "-", 17: "fifth", 32: "finalextra"}.get(i, "."))
        row[-1] = f"QA-{i:03d}"
    with path.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(rows)
    subprocess.run([sys.executable, str(PROJ / "shoot.py"), "render", str(shot), str(take)], check=True)
    with Image.open(take / "frames" / "00001.png") as img:
        assert img.getpixel((100, 50)) == (255, 30, 230, 255)
    with Image.open(take / "frames" / "00032.png") as img:
        assert img.getpixel((300, 180)) == (35, 237, 255, 255)
    return take


def inspect_pdf(path, state, receipt):
    all_frames = Counter()
    pairs = {}
    state["printed_pages"] = []
    with fitz.open(path) as doc:
        state["pdf_pages"] = len(doc)
        state["pdf_producer"] = doc.metadata["producer"]
        receipt()
        assert len(doc) == 8, (len(doc), doc.metadata)
        for index, page in enumerate(doc):
            first = (index // 2) * 8 + 1
            expected = list(range(first, first + 8))
            is_second = index % 2 == 1
            dimensions_pt = tuple(page.rect)[2:]
            dimensions_mm = [n * 25.4 / 72 for n in dimensions_pt]
            assert abs(dimensions_mm[0] - 297) < .35 and abs(dimensions_mm[1] - 210) < .35, dimensions_mm
            text = page.get_text()
            squashed = re.sub(r"\s+", "", text)
            assert f"格{first:03d}—{first + 7:03d}层" + ("5—5/5" if is_second else "1—4/5") in squashed, text[:220]
            assert f"{index + 1:02d}/08" in squashed, text[-200:]
            for heading in ("port", "light", "boat", "foam", "topqa"):
                assert (heading in set(text.splitlines())) == (is_second == (heading == "topqa")), (heading, text[:300])
            frame_words = [word for word in page.get_text("words") if re.fullmatch("[0-9]{3}", word[4])]
            frames = [int(word[4]) for word in frame_words]
            assert frames == expected, (index, frames)
            all_frames.update(frames)
            assert [int(n) for n in re.findall(r"QA-([0-9]{3})", text)] == expected, (index, text)
            for frame in frames:
                sec, tick = divmod(frame - 1, 12)
                assert f"00:{sec:02d}+{tick:02d}" in text, (index, frame)
            if index == 7:
                assert "\nfinalextra\n" in text and "00:02+07" in text
            # Ignore tiny CSS tiles and cel thumbnails. The only full-width raster in a
            # row is its composite; confirm its intersection with each PDF frame label.
            composites = []
            for img in page.get_image_info(hashes=True):
                r = fitz.Rect(img["bbox"])
                if r.width >= 58 and r.height >= 30 and 100 < r.x0 < 135 and img["width"] >= 100:
                    composites.append((r, img))
            composites.sort(key=lambda entry: entry[0].y0)
            assert len(composites) == 8, (index, [(tuple(r), i["width"]) for r,i in composites])
            entries = []
            for word, (r, img) in zip(frame_words, composites):
                assert r.contains(fitz.Point(r.x0 + 1, (word[1] + word[3])/2)), (index, word, r)
                assert (page.rect + (5, 5, -5, -5)).contains(r), (index, r)
                center_pad = max(1, min(r.width, r.height)*.08)
                px = page.get_pixmap(clip=r + (center_pad, center_pad, -center_pad, -center_pad), alpha=False)
                palette = Image.frombytes("RGB", (px.width, px.height), px.samples).getcolors(px.width * px.height)
                assert len(palette) >= 10, (index, word[4], len(palette))
                if index == 7 and word[4] == "032":
                    assert any(g > 180 and b > 180 and red < 100 and n >= 10 for n,(red,g,b) in palette), "extra layer cyan lost in frame 032 PDF"
                entries.append({"frame": int(word[4]), "box_pt":list(r), "raster_colors":len(palette),
                                "raster_digest":img["digest"].hex()})
            if is_second:
                assert pairs[first] == [item["raster_digest"] for item in entries], (index, "repeated composites differ")
            else:
                pairs[first] = [item["raster_digest"] for item in entries]
            # The PDF must preserve all rows, headers and the last footer away from
            # the physical edges, not merely a present page object.
            assert all((page.rect + (3, 3, -3, -3)).contains(fitz.Rect(box[:4])) for box in page.get_text("blocks")), index
            state["printed_pages"].append({"page":index+1,"layer_slice":"5" if is_second else "1–4",
                                           "page_mm":dimensions_mm,"frames":frames, "notes":expected,
                                           "composites":entries})
            receipt()
        assert all_frames == {i:2 for i in range(1,33)}, all_frames
        state["final_frame"] = {"frame":"032","timecode":"00:02+07","fifth_layer_cel":"finalextra"}
        state["status"] = "PASS_DIGITAL"
        receipt()


def run(project, out):
    state = {"scope":"real Chromium PDF digital print only", "status":"RUNNING"}
    def receipt():
        (out / "checkpoints.json").write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")
    receipt()
    with tempfile.TemporaryDirectory() as raw:
        try:
            take = create_fixture(project, Path(raw))
            with serve(take) as url, sync_playwright() as driver:
                with driver.chromium.launch(executable_path=shutil.which("chromium")) as browser:
                    state["chromium"] = browser.version
                    page = browser.new_page(service_workers="block", viewport={"width":1300,"height":960})
                    errors, blocked, failures, non_ok = [], [], [], []
                    def local_only(route):
                        parsed = urlsplit(route.request.url)
                        if (f"{parsed.scheme}://{parsed.netloc}" == url
                            and (parsed.path == "/proof.html" or re.fullmatch(r"/(?:frames|proof-cels)/[0-9]+\.png",parsed.path))):
                            route.continue_()
                        else:
                            blocked.append(route.request.url)
                            route.abort()
                    page.route("**/*", local_only)
                    page.on("requestfailed", lambda r: failures.append([r.url,r.failure]))
                    page.on("response", lambda r: non_ok.append([r.url,r.status]) if not r.ok else None)
                    page.on("pageerror", lambda err: errors.append(str(err)))
                    page.goto(url + "/proof.html", wait_until="load")
                    page.evaluate("document.fonts.ready")
                    page.emulate_media(media="print")
                    media = page.locator("img").evaluate_all("""async els => Promise.all(els.map(async img => {
                        let decoded=true; try{await img.decode()}catch(e){decoded=false}
                        return {src:img.getAttribute('src'),loaded:decoded && img.complete && img.naturalWidth > 0
                                && img.naturalHeight > 0, composite:img.matches('img.img')};
                    }))""")
                    sections = page.locator("section.page").evaluate_all("""els => els.map(sec => ({
                        frames:[...sec.querySelectorAll('tr[data-frame]')].map(row=>+row.dataset.frame),
                        heads:[...sec.querySelectorAll('th')].map(cell=>cell.textContent)
                    }))""")
                    state.update({"dom_sections":sections, "media":media, "blocked":blocked, "request_failures":failures,
                                  "bad_http":non_ok, "page_errors":errors})
                    receipt()
                    assert len(sections) == 8
                    assert not blocked and not failures and not non_ok and not errors
                    assert all(img["loaded"] for img in media) and len(media) > 64
                    assert Counter(img["src"] for img in media if img["composite"]) == {f"frames/{n:05}.png":2 for n in range(1,33)}
                    page.pdf(path=out / "five-layer-A4.pdf", prefer_css_page_size=True, print_background=True)
                    assert not blocked and not failures and not non_ok and not errors
            inspect_pdf(out / "five-layer-A4.pdf", state, receipt)
        except Exception as ex:
            state.update({"status":"CHECK_FAILED", "error":repr(ex)})
            receipt()
            raise
    print(f"Verified Chromium {state['chromium']}, {state['pdf_pages']} A4 landscape pages, 32 frames and notes in both layer slices, readable frame 032 and fifth cel; decoded {len(state['media'])} image elements.")


if __name__ == "__main__":
    root, output = map(lambda s: Path(s).resolve(), sys.argv[1:])
    output.mkdir(parents=True, exist_ok=True)
    run(root, output)
