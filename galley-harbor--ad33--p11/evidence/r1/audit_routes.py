"""Trace real Chromium's native playback to its network responses and packaged media.

Run: python3 audit_routes.py ARCHIVED_PROJECT --require-blob > route-map.json
Requires Python Playwright and Chromium. The browser makes no participant responses.
For older HTTP-media builds omit --require-blob, which enables a path-only native check.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


OBSERVER = """{
  const nativePlay = HTMLMediaElement.prototype.play;
  window.techPlayed = [];
  HTMLMediaElement.prototype.play = function (...args) {
    window.techPlayed.push(this);
    return nativePlay.apply(this, args);
  };
}"""

PROGRESS = """index => {
  const a = window.techPlayed[index];
  if (a && !a.paused && a.currentTime >= 0.1 && a.currentSrc) {
    return {url: a.currentSrc, seconds: a.currentTime, duration: a.duration};
  }
}"""

BLOB_HASH = """async index => {
  const media = window.techPlayed[index];
  const url = media.currentSrc;
  if (!url.startsWith("blob:")) throw Error("Native media has no Blob URL");
  const response = await fetch(url);
  if (!response.ok) throw Error("Could not reread the active Blob");
  const buffer = await response.arrayBuffer();
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  if (media.currentSrc !== url) throw Error("Native media changed during inspection");
  return {bytes:buffer.byteLength, sha256:Array.from(new Uint8Array(digest),
    b => b.toString(16).padStart(2, "0")).join("")};
}"""


def check(ok, error):
    if not ok:
        raise ValueError(error)


def inspect_click(page, project, responses, order, cue, label, require_blob):
    before_network = len(responses)
    before_play = page.evaluate("window.techPlayed.length")
    page.locator("#play" + label).click()
    native = page.wait_for_function(PROGRESS, arg=before_play, timeout=10000).json_value()
    part = "one" if (order == "ab") == (label == "A") else "two"
    expected = f"audio/windows/{cue:02}/{part}.flac"
    packed = (project / expected).read_bytes()
    expected_sha = sha256(packed).hexdigest()
    # Observe Chromium's own requests. No extra HTTP GET is used to fetch an expected filename.
    matches = [(idx, response) for idx, response in enumerate(responses)
               if urlsplit(response.url).path.lstrip("/") == expected and response.ok]
    check(matches, f"No successful network response for {expected}")
    idx, response = matches[-1]
    blob = native["url"].startswith("blob:")
    network_sha = None
    active = None
    if blob:
        body = response.body()
        network_sha = sha256(body).hexdigest()
        active = page.evaluate(BLOB_HASH, before_play)
        check(network_sha == active["sha256"] == expected_sha, f"Released/network/active digest mismatch: {expected}")
        check(len(body) == active["bytes"] == len(packed), f"Released/network/active size mismatch: {expected}")
    else:
        check(not require_blob, "Expected verified Blob playback; got direct HTTP media")
        check(urlsplit(native["url"]).path.lstrip("/") == expected, "Direct HTTP source differs from selected asset")
    page.locator("#stop").click()
    return dict(cue=cue, label=label, master_by_sample_identity="harbor" if part == "one" else "galley",
                src=urlsplit(response.url).path.lstrip("/"), network_status=response.status,
                network_request_type=response.request.resource_type, response_seen_after_click=idx >= before_network,
                response_body_sha256=network_sha, current_src_scheme=urlsplit(native["url"]).scheme,
                active_blob=active, encoded_sha256=expected_sha, bytes=len(packed),
                native_time=round(native["seconds"], 4), duration=native["duration"])


def run(project, chromium, require_blob):
    orders = {}
    server = subprocess.Popen([sys.executable, "-B", "-u", str(project / "src/serve.py"),
                               "--root", str(project)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        entry = server.stdout.readline().strip().rsplit("/", 1)[0]
        check(entry.startswith("http://127.0.0.1:"), "Local player server failed to start")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=chromium)
            version = browser.version
            for order, size in [("ab", {"width": 1100, "height": 800}), ("ba", {"width": 375, "height": 770})]:
                context = browser.new_context(viewport=size)
                page = context.new_page()
                responses = []

                def observed(response):
                    path = urlsplit(response.url)
                    if path.scheme in ("http", "https") and path.path.endswith(".flac"):
                        responses.append(response)

                page.on("response", observed)
                page.add_init_script(OBSERVER)
                page.goto(f"{entry}/listen.html?order={order}")
                events = []
                for cue in range(1, 7):
                    page.locator("#windows button").nth(cue-1).click()
                    for label in ["A", "B"]:
                        events.append(inspect_click(page, project, responses, order, cue, label, require_blob))
                orders[order] = {"viewport": size, "native_playback_observations": events}
                context.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
    return dict(kind="TECH_ONLY_NATIVE_ROUTE_MAP", participant_responses=0, require_blob=require_blob,
                chromium_version=version, orders=orders)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium") or shutil.which("chromium-browser"))
    parser.add_argument("--require-blob", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.project.resolve(), args.chromium, args.require_blob), indent=2))
