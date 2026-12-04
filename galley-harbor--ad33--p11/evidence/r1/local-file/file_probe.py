"""Check the P11 anonymous listening page from disk in real Chromium.

Usage: python3 file_probe.py /path/to/frozen/project /path/to/output
Requires system chromium, Python Playwright; no server or special file-access flag.
No listener answers are entered.
"""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


@contextmanager
def entrypoint(project, exercise_reader):
    if not exercise_reader:
        yield (project / "listen.html").as_uri()
        return
    # The adapter selects the local File API branch in a localhost browser test.
    # It neither navigates to file:// nor grants permissions to the browser.
    class ReaderHarness(SimpleHTTPRequestHandler):
        def do_GET(self):
            if urlsplit(self.path).path == "/blind-listen.js":
                src = (project / "blind-listen.js").read_bytes()
                condition = b'const localMode = location.protocol === "file:";'
                assert src.count(condition) == 1
                js = src.replace(condition, b"const localMode = true;")
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript")
                self.send_header("Content-Length", str(len(js)))
                self.end_headers()
                self.wfile.write(js)
            else:
                super().do_GET()
    with ThreadingHTTPServer(("127.0.0.1",0),partial(ReaderHarness, directory=str(project))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/listen.html"
        finally:
            server.shutdown()


def run(project, out, exercise_reader):
    out.mkdir(parents=True, exist_ok=True)
    with entrypoint(project, exercise_reader) as url, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 375, "height": 780}, accept_downloads=True)
        page.set_default_timeout(16_000)
        schemes,script_requests,errors,remote,server_media=Counter(),[],[],[],[]

        def observe_request(req):
            u = urlsplit(req.url)
            schemes[u.scheme] += 1
            if u.scheme in ("http","https"):
                if u.hostname != "127.0.0.1":
                    remote.append(req.url)
                if u.path.startswith("/audio/"):
                    server_media.append(u.path)
            if u.path.endswith(".js"):
                script_requests.append(Path(u.path).name)

        page.on("request", observe_request)
        page.on("pageerror", lambda error: errors.append(str(error)))
        # Observe native events and digest a copy of the actual bytes being played.
        # Do not seek, change speed, dispatch synthetic media events or substitute a file.
        page.add_init_script("""{
            window.techOnlyMedia = [];
            const play = HTMLMediaElement.prototype.play;
            HTMLMediaElement.prototype.play = function(...args) {
                const audio = this;
                const row = {event_ms: {}};
                window.techOnlyMedia.push(row);
                for (const ev of ["playing", "ended"]) {
                    audio.addEventListener(ev, () => {
                        row.event_ms[ev] = performance.now();
                        if (ev === "playing") {
                            row.blob = audio.currentSrc.startsWith("blob:");
                            row.duration = audio.duration;
                            fetch(audio.currentSrc).then(response => response.arrayBuffer())
                                .then(bytes => crypto.subtle.digest("SHA-256", bytes))
                                .then(digest => row.actual_sha256 = Array.from(
                                    new Uint8Array(digest), n => n.toString(16).padStart(2, "0")
                                ).join(""));
                        }
                    }, {once:true});
                }
                return play.apply(audio, args);
            };
        }""")
        try:
            page.goto(url+"?order=ba&cue=4")
        except Exception as exc:
            if not exercise_reader and "ERR_BLOCKED_BY_ADMINISTRATOR" in str(exc):
                report = dict(kind="TECH_ONLY file:// navigation attempt", completed=False,
                              chromium=browser.version, error="ERR_BLOCKED_BY_ADMINISTRATOR",
                              scope="Browser blocked navigation before HTML execution", args="default Playwright Chromium launch",
                              attempted="file://…/listen.html?order=ba&cue=4")
                (out/"navigation.json").write_text(json.dumps(report,indent=2)+"\n")
            raise
        expect(page.locator("#windowTitle")).to_have_text("第 4 段")
        for button in ["playA", "playB", "reveal"]:
            expect(page.locator("#"+button)).to_be_disabled()
        expect(page.locator("#answer")).to_be_hidden()
        assert page.evaluate("window.techOnlyMedia.length") == 0
        page.locator("#localFolder").set_input_files(project / "audio/windows")
        expect(page.locator("#localHint")).to_contain_text("18 个片段")
        expect(page.locator("#reveal")).to_be_disabled()
        page.screenshot(path=out/"TECH_ONLY-local-selected.png", full_page=True)
        for i, label in enumerate(["B", "A"]):
            page.locator("#play"+label).click()
            expect(page.locator("#status")).to_contain_text("播放中")
            expect(page.locator("#status")).to_contain_text("已播完", timeout=16_000)
            if i == 0:
                expect(page.locator("#reveal")).to_be_disabled()
        page.locator("#reveal").click()
        expect(page.locator("#answer")).to_be_hidden()
        assert "blind-data.js" not in script_requests
        page.locator("#confirmReveal").click()
        expect(page.locator("#answer")).to_be_visible()
        assert "blind-data.js" in script_requests
        for field in ["noteA", "noteB", "noteSame"]:
            assert page.locator("#"+field).get_attribute("readonly") is not None
            assert page.locator("#"+field).input_value() == ""
        page.screenshot(path=out/"TECH_ONLY-local-confirmed.png", full_page=True)
        with page.expect_download() as download:
            page.locator("#save").click()
        file = out/"TECH_ONLY-file-ba.json"
        assert download.value.failure() is None
        download.value.save_as(file)
        result = json.loads(file.read_text())
        assert result["order"] == "ba" and result["first_reveal"]["cue"] == 4
        assert result["records"][3]["before_any_reveal"] == {"A":"", "B":"", "common":""}
        media = page.evaluate("window.techOnlyMedia")
        events = result["playback"]
        assert len(media) == len(events) == 2
        for expected_seq, (entry, native, label, name) in enumerate(zip(
            events, media, ("B","A"), ("one","two")
        ), 1):
            source = f"audio/windows/04/{name}.flac"
            expected = hashlib.sha256((project / source).read_bytes()).hexdigest()
            assert entry["seq"] == entry["playback_seq"] == expected_seq
            assert entry["source"] == source and entry["track"] == label and entry["cue"] == 4
            assert entry["status"] == "ended" and entry["source_verified"] is True
            assert entry["source_sha256"] == entry["received_sha256"] == native["actual_sha256"] == expected
            assert native["blob"] and abs(native["duration"] - 9.21) < .001
            assert native["event_ms"]["ended"] - native["event_ms"]["playing"] >= 8800
            assert abs(entry["position_seconds"] - 9.21) < .01
        assert not remote and not server_media, (remote,server_media)
        if not exercise_reader:
            assert schemes["http"] == schemes["https"] == 0, schemes
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        report = dict(kind=("TECH_ONLY localhost File API component harness; file:// origin not exercised"
                            if exercise_reader else "TECH_ONLY independent file:// check"),
                      response_fields="all blank, no human collection",
                      external_http_requests=remote, http_media_requests=server_media,
                      chromium=browser.version, viewport=[375,780], order="ba", cue=4,
                      native_observations=media, requests_by_scheme=schemes,
                      source_page_scripts=script_requests, page_errors=errors,
                      playback_order=[event["track"] for event in events],
                      first_reveal=result["first_reveal"], downloaded=file.name)
        (out/"summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
        print(json.dumps(report, ensure_ascii=False))
        browser.close()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--exercise-reader-over-http",action="store_true",
                        help="Test the file picker component using localhost; does not cover file:// navigation.")
    a=parser.parse_args()
    run(a.project.resolve(), a.output.resolve(), a.exercise_reader_over_http)
