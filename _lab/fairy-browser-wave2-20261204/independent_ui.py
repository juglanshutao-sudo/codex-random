"""Real browser supplement, no project writes or non-loopback access."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from pathlib import Path
from threading import Thread
import json
import os
import re
import struct
import sys

from playwright.sync_api import expect, sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(root):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=root)) as srv:
        t = Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            yield f"http://127.0.0.1:{srv.server_port}/"
        finally:
            srv.shutdown()
            t.join()


def wired_context(browser, url, mobile=False):
    context = browser.new_context(
        viewport={"width": 390 if mobile else 1280, "height": 844 if mobile else 900},
        is_mobile=mobile, has_touch=mobile, device_scale_factor=1,
        reduced_motion="reduce", accept_downloads=True, service_workers="block",
    )
    here = urlsplit(url).netloc
    errors, forbidden, responses = [], [], []
    def request(route):
        u = urlsplit(route.request.url)
        if u.scheme in ("data", "blob") or (u.scheme == "http" and u.netloc == here):
            route.continue_()
        else:
            forbidden.append(route.request.url)
            route.abort()
    context.route("**/*", request)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: responses.append((r.status, r.url)) if r.status >= 400 and not r.url.endswith("/favicon.ico") else None)
    return context, page, (errors, forbidden, responses)


def sunset(browser, url, out):
    traces = []
    for mobile in (False, True):
        ctx, page, problems = wired_context(browser, url, mobile)
        page.goto(url + ("dusk-air.html" if mobile else "index.html"))
        expect(page.locator("#city-title")).to_have_text("雷克雅未克")
        page.locator('[data-preset="comeback"]').click()
        expect(page.locator("#city-title")).to_have_text("特罗姆瑟")
        expect(page.locator("#offset")).to_have_value("15")
        assert float(page.locator("#sky-angle").inner_text().replace("−","-").removesuffix("°")) < 0
        sunrise = page.locator("#flight-event").get_by_role("button", name=re.compile("机上日出"))
        sunrise.click()
        on_crossing = float(page.locator("#sky-angle").inner_text().replace("−","-").removesuffix("°"))
        assert abs(on_crossing) <= 0.1, on_crossing
        pos = int(page.locator("#seek").input_value())
        assert 0 < pos < 360, pos
        expect(page.locator("#elapsed")).not_to_have_text("00:00")
        assert "机上" in (page.locator("#chart").get_attribute("aria-label") or "")
        page.screenshot(path=out / ("sunrise-mobile-offline.png" if mobile else "sunrise-desktop.png"))
        page.locator("#rate").select_option("30")
        page.locator("#play").click()
        expect(page.locator("#scene-state")).to_have_text("模拟飞行中")
        page.wait_for_function("(p) => Number(document.querySelector('#seek').value)>p", arg=pos)
        page.locator("#play").click()
        expect(page.locator("#scene-state")).to_have_text("回放暂停")
        page.locator("#duration").select_option("60")
        expect(page.locator("#seek")).to_have_value("0")
        expect(page.locator("#total")).to_have_text("01:00")
        page.locator("#reset").click()
        expect(page.locator("#city-title")).to_have_text("雷克雅未克")
        expect(page.locator("#total")).to_have_text("06:00")
        assert not any(problems), problems
        traces.append(dict(mobile=mobile, entry="dusk-air.html" if mobile else "index.html", sunrise_min=pos, altitude_deg=on_crossing, playback_pause_and_reset=True))
        ctx.close()
    return traces


def chladni(browser, url, out):
    traces = []
    for mobile in (False, True):
        ctx, page, problems = wired_context(browser, url, mobile)
        page.goto(url)
        expect(page.locator("#freqValue")).to_have_value("800")
        page.locator("#run").click()
        expect(page.locator("#status")).to_contain_text("已暂停")
        old = page.locator("#plate").evaluate("c => c.toDataURL()")
        page.locator("#scatter").click()
        page.wait_for_function("before => document.querySelector('#plate').toDataURL() !== before", arg=old)
        page.locator("#freqValue").fill("160")
        page.locator("#freqValue").press("Enter")
        expect(page.locator("#frequency")).to_have_value("160")
        page.locator("#freqUp").click()
        expect(page.locator("#freqValue")).to_have_value("161")
        page.locator("#freqDown").click()
        expect(page.locator("#freqValue")).to_have_value("160")
        page.locator("#run").click()
        expect(page.locator("#status")).to_contain_text("激振中")
        page.locator("#save").click()
        expect(page.locator("#count")).to_have_text("1")
        page.reload()
        expect(page.locator("#count")).to_have_text("1")
        page.locator("#openCabinet").click()
        expect(page.locator("#cabinet")).to_be_visible()
        expect(page.locator(".cab-card")).to_have_count(1)
        expect(page.locator(".cab-card")).to_contain_text("160")
        page.screenshot(path=out / ("cabinet-mobile.png" if mobile else "cabinet-desktop.png"))
        with page.expect_download() as dl:
            page.locator('[data-cab-action="export"]').click()
        artifact = out / ("plate-mobile.png" if mobile else "plate-desktop.png")
        dl.value.save_as(artifact)
        data = artifact.read_bytes()
        assert data.startswith(b"\x89PNG\r\n\x1a\n")
        assert struct.unpack(">II",data[16:24]) == (1200, 1500)
        page.locator('[data-cab-action="restore"]').click()
        expect(page.locator("#cabinet")).to_be_hidden()
        expect(page.locator("#freqValue")).to_have_value("160")
        assert not any(problems), problems
        traces.append(dict(mobile=mobile, changed_visible_canvas=True, restored_Hz=160, downloaded_png_px=[1200,1500]))
        ctx.close()
    return traces


if __name__ == "__main__":
    name, root, dest = sys.argv[1:]
    out = Path(dest)
    with serve(root) as url, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ["CHROMIUM"], args=["--no-sandbox"])
        receipt = {"chromium": browser.version, "project_ui": name, "results": {"sunset": sunset, "chladni": chladni}[name](browser, url, out)}
        browser.close()
    (out / "results.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(receipt, ensure_ascii=False))
