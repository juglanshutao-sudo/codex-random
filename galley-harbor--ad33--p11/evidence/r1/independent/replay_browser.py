"""Independent Chromium regression. Usage: python replay_browser.py PROJECT OUTPUT."""
import argparse
import asyncio
import hashlib
import json
import shutil
import sys
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse

from playwright.async_api import async_playwright

def dump(file, obj):
    file.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")

async def inspect(browser, base, root, out, order, viewport):
    ctx = await browser.new_context(viewport=viewport, accept_downloads=True)
    tab = await ctx.new_page()
    tab.set_default_timeout(17000)
    loc = tab.locator
    req, errors = [], []
    tab.on("request", lambda r: req.append(urlparse(r.url).path.lstrip("/")))
    tab.on("pageerror", lambda exc: errors.append(str(exc)))
    report = {"kind":"TECH_ONLY", "order":order, "viewport":viewport}
    async def file(tag):
        async with tab.expect_download() as dl:
            await loc("#save").click()
        path = out / f"{order}-{tag}.json"
        await (await dl.value).save_as(path)
        return json.loads(path.read_text())
    async def done(track):
        await loc("#play"+track).click()
        await tab.wait_for_function("track=>document.querySelector('#status').textContent.startsWith(track+' 已播完')", arg=track)
    async def cue(num):
        await loc("#windows button").nth(num-1).click()
    def expected(cue, track):
        files = {"A":"one" if order=="ab" else "two","B":"two" if order=="ab" else "one","Dry":"dry"}
        return f"audio/windows/{cue:02d}/{files[track]}.flac"
    await tab.goto(base + "listen.html?order="+order)
    assert await loc("#reveal").is_disabled()
    assert not await loc("#playDry").is_visible() and not await loc("#returnLink").is_visible()
    assert not any(x.endswith("blind-data.js") for x in req)
    # The genuine browser rejects a corrupt FLAC response, then retries the clean file.
    first_fail = True
    async def route_bad(route):
        nonlocal first_fail
        if first_fail:
            first_fail = False
            await route.fulfill(body=b"TECH_ONLY intentionally invalid media",content_type="audio/flac")
        else:
            await route.continue_()
    await tab.route("**/"+expected(2,"A"),route_bad)
    await cue(2)
    await loc("#playA").click()
    await tab.wait_for_function("document.querySelector('#status').textContent.includes('未能播放')")
    assert await loc("#reveal").is_disabled()
    await loc("#playA").click()
    await tab.wait_for_function("parseFloat(document.querySelector('#time').textContent) >= 0.5")
    await cue(4)
    await done("B")
    assert await loc("#reveal").is_disabled()
    # In a different cue, no transfer of completion or partial playback permission.
    await cue(2)
    assert await loc("#reveal").is_disabled()
    await cue(4)
    await done("A")
    assert not await loc("#reveal").is_disabled()
    fields = {"noteA":"A", "noteB":"B", "noteSame":"common"}
    notes = {k:f"TECH_ONLY {order} 初始 {v}" if v!="B" else "" for k,v in fields.items()}
    for k,text in notes.items(): await loc("#"+k).fill(text)
    await loc("#reveal").click()
    assert await loc("#confirmation").is_visible() and not await loc("#answer").is_visible()
    await loc("#cancelReveal").click()
    assert not await loc("#confirmation").is_visible() and await loc("#noteA").is_editable()
    before = await file("before")
    assert before["locked_at"] is None and before["first_reveal"] is None
    assert not any(x.endswith("blind-data.js") for x in req)
    assert not await loc("#returnLink").is_visible()
    await tab.screenshot(path=out/(order+"-blind.png"),full_page=True)
    await loc("#reveal").click()
    await loc("#confirmReveal").click()
    await loc("#answer").wait_for()
    rates = []
    for number in range(1,7):
        await cue(number)
        for k in fields: assert not await loc("#"+k).is_editable()
        assert await loc("#postNote").is_editable()
        rates.append(await loc("#answer").is_visible())
    assert rates == [False,False,False,True,False,False]
    await cue(4)
    assert {k:await loc("#"+k).input_value() for k in fields} == notes
    await loc("#postNote").fill("TECH_ONLY 单列补记")
    await loc("#playDry").click()
    await tab.wait_for_function("parseFloat(document.querySelector('#time').textContent) >= 0.5")
    await loc("#stop").click()
    after = await file("after")
    rec = after["records"][3]
    assert rec["post_reveal_note"]=="TECH_ONLY 单列补记"
    assert rec["pre_reveal"]==rec["before_any_reveal"]=={v:notes[k] for k,v in fields.items()}
    assert {key:rec[key] for key in rec["pre_reveal"]} == rec["pre_reveal"]
    for row in after["records"]:
        if row["cue"]!=4: assert row["before_any_reveal"]=={"A":"","B":"","common":""}
    ordered=[(2,"A","failed"),(2,"A","interrupted"),(4,"B","ended"),(4,"A","ended"),(4,"Dry","interrupted")]
    assert [(e["cue"],e["track"],e["status"]) for e in after["playback"]]==ordered
    assert [e["seq"] for e in after["playback"]]==[1,2,3,4,5]
    assert [e["playback_seq"] for e in after["playback"]]==[None,1,2,3,4]
    assert after["playback"][0]["position_seconds"]==0
    assert [e["after_any_reveal"] for e in after["playback"]]==[False]*4+[True]
    asset_requests=[u for u in req if u.endswith(".flac")]
    assert [expected(c,t) for c,t,s in ordered]==asset_requests
    anchor_rows=json.loads((root/"audio"/"windows"/"levels.json").read_text())
    for event, path in zip(after["playback"],asset_requests):
        assert event["source"]==path
        # Failure rows identify the intended source. All ordinary/retried successful responses are original files.
        assert event["source_sha256"]==hashlib.sha256((root/path).read_bytes()).hexdigest()
        meta=anchor_rows[event["cue"]-1]
        assert [event[key] for key in ("start_frame","frames","anchor_offset")]==[meta[key] for key in ("start_frame","frames","anchor_offset")]
        if event["status"]=="ended": assert abs(event["position_seconds"]-meta["frames"]/48000)<0.03
    assert not errors
    assert await tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    await tab.screenshot(path=out/(order+"-revealed.png"),full_page=True)
    report.update(requests=req, page_errors=errors, reveal_visible_by_cue=rates,
                  actual_playback=[{k:e[k] for k in ("seq","playback_seq","cue","track","status","source","position_seconds")} for e in after["playback"]],
                  revealed_text=await loc("#answer").inner_text(),locked_at=after["locked_at"], first_reveal=after["first_reveal"])
    await ctx.close()
    return report

async def main(root,out):
    sys.path.insert(0,str(root/"src"));from serve import create_server
    out.mkdir(parents=True,exist_ok=True)
    with create_server(root) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        base=f"http://127.0.0.1:{server.server_port}/"
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            reports=await asyncio.gather(inspect(browser,base,root,out,"ab",dict(width=1120,height=900)),inspect(browser,base,root,out,"ba",dict(width=360,height=780)))
            dump(out/"report.json",dict(observation="TECH_ONLY; no human observation",browser=browser.version,reports=reports))
            await browser.close()
        server.shutdown()

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("project",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args(); asyncio.run(main(args.project.resolve(),args.output.resolve()))
