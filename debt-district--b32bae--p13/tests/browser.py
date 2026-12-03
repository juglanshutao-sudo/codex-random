"""Play four shifts through visible controls and exercise export/import. Run from project root."""
import argparse, json, tempfile, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--write-evidence",action="store_true")
parser.add_argument("--write-v3",action="store_true",help="Write V3 screenshots and journey only")
args=parser.parse_args()
steps=[]
class QuietFileHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

url="http://127.0.0.1:48113/"
with ThreadingHTTPServer(("127.0.0.1",48113),partial(QuietFileHandler,directory=root)) as server, tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    out=root/"evidence" if args.write_evidence else Path(temp)
    samples=root/"examples" if args.write_evidence else Path(temp)
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1360,"height":930},device_scale_factor=1)
    errors=[]
    page.on("pageerror",lambda exc:errors.append(str(exc)))
    page.goto(url)
    def op(command): page.locator('[data-op="'+command+'"]').last.click()
    def phase(value): expect(page.locator("#phase")).to_have_text(value)
    def snapshot(label):
        steps.append({"label":label,"level":page.locator("#levelname").inner_text(),"phase":page.locator("#phase").inner_text(),"balances":page.locator(".node .amount").all_text_contents(),"ledger":page.locator("#log").inner_text()})
    def check_text(text): expect(page.locator("#panel")).to_contain_text(text)
    def download(filename):
        page.locator("#archive").click()
        with page.expect_download() as download: op("download")
        path=samples/filename
        download.value.save_as(path)
        page.locator("#close").click()
        return path
    page.screenshot(path=str(out/"blind-desktop.png"),full_page=True)
    snapshot("初次进入，单笔欠款")
    op("prove");check_text("仍可偿还")
    op("move 0 -1");op("undo");snapshot("贷出后撤销，余额复原")
    for _ in range(6): op("move 0 -1")
    check_text("本次手数用尽");op("witness");expect(page.locator("#dialogbody")).to_contain_text("3 / 3 种可偿还");page.locator("#close").click()
    snapshot("六步未结清，仅判单次超时")
    op("retry");op("move 0 -1")
    before_tab = page.evaluate("localStorage.getItem('debt-district-shift-v1')")
    before_balances = page.locator(".node .amount").all_text_contents()
    op("level 0")
    assert page.evaluate("localStorage.getItem('debt-district-shift-v1')") == before_tab
    assert page.locator(".node .amount").all_text_contents() == before_balances
    page.reload();phase("正在调度")
    assert page.locator(".node .amount").all_text_contents() == before_balances
    snapshot("再点本章和刷新均保留第二次挑战的已用手数与余额")
    op("undo");op("move 0 1");check_text("本单结清");snapshot("第一关守住")
    op("level 1");op("dispatch");op("prove");check_text("预报失守");snapshot("第二关错误拨款被反例攻破")
    op("witness");expect(page.locator("#dialogbody")).to_contain_text("根余额 -1");page.locator("#close").click()
    op("retry");op("grant 3");op("dispatch");phase("正在调度")
    page.screenshot(path=str(out/"play-desktop.png"),full_page=True)
    saved=download("in-progress.json")
    play_start=page.locator(".node .amount").all_text_contents()
    op("move 0 1");op("node 3");op("move 3 -1");check_text("本单结清");snapshot("第二关在东仓拨款，两步清债")
    op("level 2");op("grant 0");op("forecast 2");op("dispatch");op("hint");check_text("可尝试")
    for i,sign in [(1,1),(2,1),(4,-1)]:op("node "+str(i));op(f"move {i} {sign}")
    check_text("本单结清");snapshot("第三关守住两次集中提款")
    op("witness");expect(page.locator("#dialogbody")).to_contain_text("15 / 15 种可偿还")
    op("forward");op("back");page.locator("#close").click()
    op("level 3");op("take 0");op("take 0");op("judge");check_text("这单可以偿还");snapshot("第四关提款点选错")
    op("retry");op("node 5");op("take 5");op("remove 5");op("take 5");op("take 5");op("judge")
    check_text("找到破产单");snapshot("第四关在灯塔连续提款找到反例")
    page.screenshot(path=str(out/"settlement-desktop.png"),full_page=True)
    op("witness");expect(page.locator("#dialogbody")).to_contain_text("根余额");page.screenshot(path=str(out/"proof-desktop.png"),full_page=True);page.locator("#close").click()
    op("summary");expect(page.locator("#dialogbody")).to_contain_text("4 / 4");page.locator("#close").click()
    download("completed-shift.json")
    page.locator("#archive").click()
    page.locator("#upload").set_input_files({"name":"broken.json","mimeType":"application/json","buffer":b'{"format":"bad"}'})
    expect(page.locator("#toast")).to_contain_text("当前班次已保留")
    page.locator("#upload").set_input_files(str(saved));expect(page.locator("#modal")).not_to_be_visible()
    assert page.locator(".node .amount").all_text_contents()==play_start
    page.reload();phase("正在调度")
    assert page.locator(".node .amount").all_text_contents()==play_start
    snapshot("重新导入与刷新恢复同一拨款局")
    phone=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,device_scale_factor=1,has_touch=True)
    phone.goto(url)
    phone.screenshot(path=str(out/"blind-mobile.png"),full_page=True)
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    phone.locator('[data-op="move 0 1"]').click()
    expect(phone.locator("#panel")).to_contain_text("本单结清")
    v3 = root/"evidence"/"v3" if args.write_v3 else Path(temp)
    results = []
    def observed(name):
        results.append({"name":name,"level":page.locator("#levelname").inner_text(),
                        "balances":page.locator(".node .amount").all_text_contents(),
                        "panel":page.locator("#panel").inner_text()})
    # Induce a soluble position whose shortest route exceeds the clock.
    op("level 0")
    for _ in range(4):op("move 0 -1")
    op("hint");check_text("最短 5 手");check_text("本轮剩 2 手");check_text("还差 3 手")
    observed("可还但本轮剩余手数不足")
    op("undo");check_text("最短 4 手");check_text("本轮剩 3 手")
    op("undo");check_text("最短 3 手");check_text("本轮剩 4 手")
    observed("连续撤销后，手数预算恢复可行")
    op("level 2");op("grant 3");op("dispatch");op("node 1");op("move 1 1")
    op("hint");check_text("最短 1 手");check_text("本轮剩 11 手");check_text("盐栈贷出")
    observed("旧参考需要三步，当前一手可清债")
    page.screenshot(path=str(v3/"strategy-desktop.png"),full_page=True)
    with page.expect_download() as saved_counter:
        page.locator("#archive").click();op("download")
    counter_file=v3/"one-move-shift.json"
    saved_counter.value.save_as(counter_file);page.locator("#close").click()
    page.locator(".coach").get_by_role("button",name="选中盐栈").click()
    op("move 4 -1");check_text("本单结清");check_text("本次 2 手，最短 2 手")
    observed("按提示清债并核对整单最短手数")
    page.set_viewport_size({"width":390,"height":844});op("level 1");op("dispatch");op("hint")
    check_text("此单无法清债");assert page.locator(".coach").get_by_text("最短",exact=False).count()==0
    observed("破产单打开证据前不显示虚构距离")
    page.screenshot(path=str(v3/"bankrupt-mobile.png"),full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    page.locator(".coach").get_by_role("button",name="查看破产证据").click()
    expect(page.locator("#dialogbody")).to_contain_text("根余额 -1");page.locator("#close").click()
    phase("正在调度");op("prove");check_text("预报失守")
    page.locator("#archive").click();page.locator("#upload").set_input_files(str(counter_file))
    expect(page.locator("#modal")).not_to_be_visible();op("hint");check_text("最短 1 手")
    expect(page.locator("#toast")).not_to_be_visible(timeout=6000)
    page.screenshot(path=str(v3/"strategy-mobile.png"),full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    (v3/"journey.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    assert not errors,errors
    report={"desktop":[1360,930],"mobile":[390,844],"pageErrors":errors,"steps":steps}
    (out/"play-session.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"observations":len(steps),"four_cleared":True,"export_import_restored":True,"mobile_tutorial":True,"page_errors":len(errors),"v3_observations":len(results)}))
    browser.close()
