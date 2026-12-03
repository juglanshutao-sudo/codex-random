"""Exercise real editor saves in same-origin tabs. Output includes the downloaded A/B files."""
import argparse
import asyncio
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import re
from pathlib import Path
import shutil
from threading import Thread

from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = json.loads((ROOT / "examples/last-ferry.json").read_text())
parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
parser.add_argument("--browser", choices=["chromium", "firefox"], default="chromium")
args = parser.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

def cue(book, actor):
    return book["scenes"][0]["actors"][actor]["marks"][-1]["cue"]

async def start(context, origin):
    page = await context.new_page()
    await page.goto(origin)
    await expect(page.locator("#sceneTitle")).to_have_text("候船室")
    return page

async def prepare(page, actor, text):
    await page.locator(f'#cueList [data-i="{actor}"][data-j="1"]').click()
    await page.locator("#cue").fill(text)

async def edit(page, actor, text):
    await prepare(page, actor, text)
    await page.locator("#apply").click()

async def exported(page, button, filename):
    async with page.expect_download() as download:
        await page.locator(button).click()
    path = out / filename
    await (await download.value).save_as(path)
    return json.loads(path.read_text())

async def saved(page):
    await expect(page.locator("#status")).to_contain_text("已存本机")

async def run(origin):
    result = {}
    async with async_playwright() as pw:
        launcher = getattr(pw, args.browser)
        opts = {"executable_path":shutil.which("chromium"), "args":["--no-sandbox"]} if args.browser == "chromium" else {}
        browser = await launcher.launch(**opts)
        result["browser"] = [args.browser, browser.version]
        context = await browser.new_context(accept_downloads=True,viewport={"width":1180,"height":820})
        a = await start(context,origin)
        await a.locator("#file").set_input_files(ROOT/"examples/last-ferry.json")
        await saved(a)
        b = await start(context,origin)
        await edit(a,0,"A 已确认：守灯人从上场口入。")
        await saved(a)
        result["A_status"] = await a.locator("#status").inner_text()
        await edit(b,1,"B 留在本页：旅客在门边停步。")
        await expect(b.locator("#open")).to_have_text("取回已存稿")
        result["B_status"] = await b.locator("#status").inner_text()
        assert "已存本机" not in result["B_status"]
        await b.screenshot(path=out/"conflict.png")
        winner = await exported(a,"#save","A-confirmed.json")
        local = await exported(b,"#save","B-local.json")
        assert cue(winner,0).startswith("A 已确认") and cue(winner,1)==cue(SAMPLE,1)
        assert cue(local,1).startswith("B 留在本页") and cue(local,0)==cue(SAMPLE,0)
        c = await start(context,origin)
        assert await exported(c,"#save","reopened.json")==winner
        await edit(b,1,"B 继续修词：停步后再回头。")
        await expect(b.locator("#status")).to_contain_text("仅保留在本页")
        b.once("dialog",lambda dialog:dialog.dismiss())
        await b.locator("#open").click()
        await expect(b.locator("#open")).to_have_text("取回已存稿")
        b.once("dialog",lambda dialog:dialog.accept())
        before_switch=await exported(b,"#open","B-before-switch.json")
        await expect(b.locator("#open")).to_have_text("打开项目")
        assert cue(before_switch,1).startswith("B 继续修词")
        assert await exported(b,"#save","B-loaded-confirmed.json")==winner
        await b.locator("#undo").click()
        await expect(b.locator("#open")).to_have_text("取回已存稿")
        assert await exported(b,"#save","B-copy-again.json")==before_switch
        b.once("dialog",lambda dialog:dialog.accept())
        async with b.expect_download():
            await b.locator("#open").click()
        await expect(b.locator("#open")).to_have_text("打开项目")
        await edit(b,1,"两人已复核：各站在自己的定点。")
        await saved(b)
        await c.reload()
        await expect(c.locator("#cueList")).to_contain_text("两人已复核")
        assert await c.locator("#cueList").get_by_text("A 已确认：守灯人从上场口入。").count()==1
        result["recovery"] = "confirmed A survived reopening, both B exports match, B resumed from confirmed A"
        await context.close()

        # Reproduce the original loss scenario end to end. Close both authors
        # before creating the recovery tab, then exchange an old-format file.
        ctx=await browser.new_context(accept_downloads=True)
        a=await start(ctx,origin)
        await a.locator("#file").set_input_files(ROOT/"examples/last-ferry.json")
        await saved(a)
        assert await exported(a,"#save","old-project-roundtrip.json")==SAMPLE
        b=await start(ctx,origin)
        await edit(a,0,"A 已确认：守灯人从上场口入。")
        await saved(a)
        await edit(b,1,"B 留在本页：旅客在门边停步。")
        await expect(b.locator("#open")).to_have_text("取回已存稿")
        assert await exported(b,"#save","B-before-close.json")==local
        await asyncio.gather(a.close(),b.close())
        assert not ctx.pages
        restored=await start(ctx,origin)
        await expect(restored.locator("#status")).to_contain_text("已恢复本机草稿")
        assert await exported(restored,"#save","reopened-after-both-closed.json")==winner
        await restored.locator("#file").set_input_files(out/"B-before-close.json")
        await saved(restored)
        assert await exported(restored,"#save","reimported-local.json")==local
        result["closed_both"]="both authors closed; fresh page contained all A fields; exported B fork reopened exactly"
        result["old_project_file"]="unchanged blocking-folio/1 fixture imported and re-exported with all fields"
        await ctx.close()

        # Both tabs opened the empty database, so both start from the same absent head.
        # Submitting both visible forms via gather removes any prescribed winner order.
        rounds=[]
        for i in range(3):
            ctx=await browser.new_context(accept_downloads=True)
            left,right=await asyncio.gather(start(ctx,origin),start(ctx,origin))
            await asyncio.gather(prepare(left,0,"同刻 A"),prepare(right,1,"同刻 B"))
            await asyncio.gather(left.locator("#apply").click(),right.locator("#apply").click())
            for p in [left,right]:
                await expect(p.locator("#status")).to_have_text(re.compile(".*(已存本机|草稿冲突).*"))
            states=await asyncio.gather(left.locator("#status").inner_text(),right.locator("#status").inner_text())
            assert sum("已存本机" in s for s in states)==1
            assert sum("草稿冲突" in s for s in states)==1
            await asyncio.gather(left.close(),right.close())
            reopened=await start(ctx,origin)
            rows=await reopened.locator("#cueList").inner_text()
            assert ("同刻 A" in rows)==("已存本机" in states[0])
            assert ("同刻 B" in rows)==("已存本机" in states[1])
            rounds.append({"states":states,"reopened": "A" if "同刻 A" in rows else "B"})
            await ctx.close()
        result["simultaneous"]=rounds

        # Hold an independent write transaction without touching the draft. This
        # forces three real UI submissions to queue before the first can commit.
        ctx=await browser.new_context()
        page=await start(ctx,origin)
        await page.evaluate("""async()=>{
          const db=await Archive.openDraftStore(), tx=db.transaction('books','readwrite');
          const store=tx.objectStore('books'); window.releaseWriter=false;
          function hold(){store.get('test-lock').onsuccess=()=>{if(!window.releaseWriter)hold()}}
          hold();tx.oncomplete=()=>db.close();
        }""")
        await edit(page,0,"连改一")
        await edit(page,1,"连改二")
        await edit(page,0,"连改三")
        assert "已存本机" not in await page.locator("#status").inner_text()
        await page.evaluate("window.releaseWriter=true")
        await saved(page)
        await page.reload()
        await expect(page.locator("#cueList")).to_contain_text("连改三")
        await expect(page.locator("#cueList")).to_contain_text("连改二")
        await expect(page.locator("#open")).to_have_text("打开项目")
        result["single_tab_queue"]="three queued UI saves restored latest lines for both actors"
        # Abort one storage write and verify no false success and no partial durable change.
        await page.evaluate("""()=>{
          const put=IDBObjectStore.prototype.put;
          IDBObjectStore.prototype.put=function(...args){
            IDBObjectStore.prototype.put=put;
            const req=put.apply(this,args);this.transaction.abort();return req;
          };
        }""")
        await edit(page,0,"构造一次事务中止")
        await expect(page.locator("#status")).to_contain_text("草稿未更新")
        check=await start(ctx,origin)
        await expect(check.locator("#cueList")).to_contain_text("连改三")
        await edit(page,0,"中止后重试成功")
        await saved(page)
        result["abort"]="explicit failure, previous confirmed cue preserved, subsequent edit committed"
        await ctx.close()

        # Seed each actual old representation before opening the application.
        for legacy in ["localStorage","IndexedDB"]:
            ctx=await browser.new_context()
            seed=await ctx.new_page()
            await seed.goto(origin+"/examples/last-ferry.json")
            book=json.loads(json.dumps(SAMPLE))
            book["scenes"][0]["actors"][0]["marks"][1]["cue"]=legacy+" 旧对白"
            if legacy=="localStorage":
                await seed.evaluate("(book)=>localStorage.setItem('blocking-folio-draft-v1',JSON.stringify(book))",book)
            else:
                await seed.evaluate("""(book)=>new Promise((resolve,reject)=>{
                  const req=indexedDB.open('blocking-folio-drafts',1);
                  req.onupgradeneeded=()=>req.result.createObjectStore('books');
                  req.onsuccess=()=>{const db=req.result,t=db.transaction('books','readwrite');
                    t.objectStore('books').put(book,'current');t.oncomplete=()=>{db.close();resolve()};t.onabort=reject};
                  req.onerror=reject;
                })""",book)
            p,q=await asyncio.gather(start(ctx,origin),start(ctx,origin))
            for tab in (p,q):
                await expect(tab.locator("#cueList")).to_contain_text(legacy+" 旧对白")
            assert await exported(p,"#save",legacy+"-migrated.json")==book
            await edit(p,0,legacy+" 新版")
            await saved(p)
            await edit(q,1,"旧标签的修订")
            await expect(q.locator("#open")).to_have_text("取回已存稿")
            if legacy=="localStorage":
                assert await p.evaluate("localStorage.getItem('blocking-folio-draft-v1')") is None
            result[legacy]="concurrent first load preserved complete old book, first new edit saved, stale tab protected"
            await ctx.close()
        await browser.close()
    return result

server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
try:
    result=asyncio.run(run(f"http://127.0.0.1:{server.server_port}"))
    (out/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False))
finally:
    server.shutdown()
