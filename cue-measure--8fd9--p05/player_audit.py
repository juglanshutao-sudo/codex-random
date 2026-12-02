"""Read a saved track through Chromium and proof its ink layout for a target width."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


MEASURE = r"""async ({source, font, size, width}) => {
    const video = document.createElement('video');
    document.body.append(video);
    const track = document.createElement('track');
    track.kind = 'subtitles';
    const loaded = new Promise((resolve, reject) => {
        track.onload = resolve;
        track.onerror = () => reject(new Error('WebVTT track failed to load'));
    });
    const url = URL.createObjectURL(new Blob([source], {type:'text/vtt'}));
    track.src = url;
    video.append(track);
    track.track.mode = 'hidden';
    let timeout;
    try {
        await Promise.race([loaded, new Promise((_, reject) => {
            timeout = setTimeout(() => reject(new Error('WebVTT track load timed out')), 8000);
        })]);
        const proof = document.createElement('div');
        Object.assign(proof.style, {display:'inline-block', width:'max-content',
            whiteSpace:'pre', fontFamily:font, fontSize:size+'px', margin:'0', padding:'0'});
        document.body.append(proof);
        const rows = [];
        for (const cue of track.track.cues) {
            proof.replaceChildren(cue.getCueAsHTML());
            await document.fonts.ready;
            const pixels = proof.getBoundingClientRect().width;
            rows.push({id:cue.id, start:cue.startTime, end:cue.endTime,
                lines:proof.innerText.split('\n'), max_line_px:pixels, overflow:pixels > width});
        }
        return rows;
    } finally { clearTimeout(timeout); URL.revokeObjectURL(url); }
}"""


def audit(path, executable, font, size, width):
    from playwright.sync_api import sync_playwright
    if size < 1 or width < 1:
        raise ValueError("font size and proof width must be positive")
    source = path.read_bytes()
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        try:
            page = browser.new_page()
            rows = page.evaluate(MEASURE, dict(source=source.decode("utf-8-sig"),
                                               font=font, size=size, width=width))
            return {"input_sha256": hashlib.sha256(source).hexdigest(), "engine": browser.version,
                    "font_css": font, "size_px": size, "limit_px": width, "cues": rows}
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("track", type=Path)
    parser.add_argument("--browser", default=shutil.which("chromium"))
    parser.add_argument("--font", default="sans-serif")
    parser.add_argument("--size", type=int, default=24)
    parser.add_argument("--width", type=int, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.track, args.browser, args.font, args.size, args.width),
                         ensure_ascii=False, indent=2))
    except (ImportError, ValueError, OSError) as error:
        parser.exit(2, f"proof: {error}\n")
