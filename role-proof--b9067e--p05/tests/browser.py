"""Run with Python Playwright, Chromium and a UTF-8 CJK system font."""
import json
from argparse import ArgumentParser
from pathlib import Path
import tempfile
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

parser = ArgumentParser()
parser.add_argument("--artifacts", type=Path, help="Write screenshots and actual exports here")
parser.add_argument("--chromium", default="/usr/bin/chromium")
args = parser.parse_args()
base = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    out = args.artifacts or Path(temp)
    out.mkdir(parents=True, exist_ok=True)
    browser = pw.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1366, "height":940}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda d: d.accept())
    page.set_default_timeout(3500)
    handler = partial(SimpleHTTPRequestHandler, directory=str(base))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    Thread(target=server.serve_forever, daemon=True).start()
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    assert page.locator("#editor h2").inner_text() == "林澈"
    assert page.get_by_role("button",name="记录回签").is_enabled()
    page.screenshot(path=out/"desktop.png")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=out/"mobile.png")
    page.locator("#mobile-roster").select_option("LC-B")
    assert page.locator("#editor .badge").inner_text() == "已确认"
    page.locator("#mobile-roster").select_option("LC-A")
    page.locator("#mobile-roster").focus()
    page.keyboard.press("Tab")
    assert page.locator("#editor input:checked, #editor input").first.is_visible()
    assert page.evaluate("document.activeElement.matches('#editor input')")
    page.set_viewport_size({"width":1366,"height":940})
    page.get_by_role("button", name="生成声明").click()
    assert page.get_by_role("button", name="下载投稿文本").is_disabled()
    page.get_by_role("button",name="关闭").click()
    page.get_by_role("button",name="记录回签").click()
    page.get_by_label("回签依据").fill("构造测试 · 邮件回复 #12")
    page.get_by_label("回复中的角色版本").fill("LC-B/CR1-2030")
    page.get_by_role("button",name="保存回签").click()
    assert "不符" in page.locator("#dialog-error").inner_text()
    page.get_by_label("回复中的角色版本").fill("LC-A/CR1-2030")
    page.get_by_role("button",name="保存回签").click()
    page.reload()
    assert page.locator("#editor .badge").inner_text() == "已确认"
    page.get_by_role("checkbox",name="结果验证",exact=False).check()
    assert page.locator("#editor .badge").inner_text() == "需重签"
    page.get_by_role("button",name="LC-B",exact=False).click()
    assert page.locator("#editor .badge").inner_text() == "已确认"
    with page.expect_download() as download:
        page.get_by_role("button",name="备份").click()
    backup = out/"roundtrip.json"
    download.value.save_as(backup)
    page.get_by_role("button",name="新建").click()
    page.get_by_label("稿件标题").fill("空白工作簿")
    page.get_by_role("button",name="创建工作簿").click()
    assert "空白工作簿" in page.locator("h1").inner_text()
    page.locator("#file").set_input_files({"name":"broken.json","mimeType":"application/json","buffer":b'{}'})
    assert "版本" in page.locator("#notice").inner_text()
    assert "空白工作簿" in page.locator("h1").inner_text()
    page.locator("#file").set_input_files(backup)
    page.wait_for_function("document.querySelector('h1').textContent.includes('潮间带')")
    page.get_by_role("button",name="生成声明").click()
    page.get_by_label("按角色").check()
    with page.expect_download() as draft:
        page.get_by_role("button",name="下载草稿").click()
    draft.value.save_as(out/"draft.txt")
    content=(out/"draft.txt").read_text()
    assert "DRAFT" in content and "Investigation: 林澈 [LC-A], 林澈 [LC-B]." in content
    page.get_by_role("button",name="关闭").click()
    page.get_by_role("button",name="添加作者").click()
    page.get_by_label("作者姓名").fill("林澈")
    page.get_by_label("短标识").fill("lc-a")
    page.get_by_role("button",name="加入名单").click()
    assert "重复" in page.locator("#dialog-error").inner_text()
    page.get_by_label("短标识").fill("LC-C")
    page.get_by_role("button",name="加入名单").click()
    assert page.locator("#editor .badge").inner_text() == "未分配"
    assert page.get_by_role("button",name="记录回签").is_disabled()
    page.locator("#file").set_input_files(base/"examples"/"same-name.json")
    page.wait_for_function("document.querySelector('#editor .id').textContent === 'LC-A'")
    with page.expect_download() as slip:
        page.get_by_role("button",name="下载复核单").click()
    slip.value.save_as(out/"review-LC-A.txt")
    assert "新增 · Writing – review & editing" in (out/"review-LC-A.txt").read_text()
    for code in ("LC-A", "TY"):
        page.locator("#roster button[data-id=" + code + "]").click()
        page.get_by_role("button",name="记录回签").click()
        page.get_by_label("回签依据").fill("构造示例 · 会议记录")
        page.get_by_role("button",name="保存回签").click()
    page.get_by_role("button",name="生成声明").click()
    with page.expect_download() as final:
        page.get_by_role("button",name="下载投稿文本").click()
    final.value.save_as(out/"final.txt")
    assert "DRAFT" not in (out/"final.txt").read_text()
    assert "林澈 [LC-A]: Investigation, Methodology, Writing – review & editing." in (out/"final.txt").read_text()
    with page.expect_download() as audit_file:
        page.get_by_role("button",name="下载回签明细").click()
    audit_file.value.save_as(out/"statement-evidence.json")
    audit = json.loads((out/"statement-evidence.json").read_text())
    assert audit["statement"] == (out/"final.txt").read_text()
    assert audit["contributors"][0]["version"] == "LC-A/CR1-2030"
    assert audit["contributors"][0]["source"] == "构造示例 · 会议记录"
    assert audit["contributors"][0]["replyVersion"] is None
    page.screenshot(path=out/"statement.png")
    assert not errors, errors
    print("PASS desktop/mobile, sign/refresh/edit, unaffected namesake, backup/restore, invalid import, inverse export, duplicate ID, empty roles, mobile navigation, keyboard focus, review slip, signed final, reply-version mismatch, receipt matches final")
    browser.close()
