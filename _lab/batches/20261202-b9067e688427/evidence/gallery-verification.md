# 最终展厅浏览器复验

以本批 `delivery.json`、16 份 `project.json` 和各自评审索引为基线。`python3 gallery.py` 与 `python3 gallery.py --check` 均以 0 退出。浏览器在 Linux 云端通过临时回环 HTTP 端口读取工作区，以 `zh-CN`、1× 像素比运行。手机采用 390 × 844 的 Chromium 触屏仿真。

16 项逐项展开并核对运行命令，检查实际作品与评审入口、本地文件以及 GitHub `main` 源码链接的目标路径。外网发布后的源码访问以批次远端核验为准。

```text
Linux-6.18.64-x86_64-with-glibc2.41 | Python 3.12.14 | Playwright 1.62.0
UTC 2026-12-03T12:48:20+00:00 | Chromium 156.0.8078.79
16 个源码 URL 与 main 的项目目录逐一匹配，16 个实际入口、评审、运行命令、最终状态和交付清单一致。
类别及逐项槽位：{"A": ["P11", "P12"], "B": ["P09", "P10"], "C": ["P05", "P07", "P08"], "D": ["P06"], "F": ["P01", "P02", "P03", "P04"], "G": ["P13", "P14", "P15", "P16"]}
桌面 1280×900：16 项身份与项目状态逐条一致，全部 51 个本地展示、运行说明、评审和媒体目标 HTTP 200、有内容；键盘焦点/运行方法折叠、小写槽位及空搜索通过。
桌面点剧照进入实际 MP4 并播放：768×432，时长 30.00s，观察到播放进度 0.32s。
手机 390×844（真实 Chromium 触摸上下文）：筛游戏 2 项，叠加“引球”只余 P09；点开游戏、打开并关闭球场手册成功。两种尺寸均无水平溢出。
页面脚本异常：0。
SHA-256 537fcb33a1729971a2ec6d07c16aab5dadbb60345b0ab5a1b19169f4009b5f8b  gallery.html
SHA-256 1361fe501cb9167af79b1e437455050f601969cdbf6e59ac7442267720489e4b  evidence/gallery-desktop.png
SHA-256 abc80aecb24018b790eb23861cd1e58f5b3ceea7e53eebdd62ca3ef53e485aa9  evidence/gallery-mobile.png
```

## 截图目视检查

逐张打开终版截图。桌面首屏左栏为标题，右栏剧照显示人物和床，播放标签清晰；筛选区下方可读到前三项及第四项入口，各行状态和操作列对齐。手机上类别与搜索框并排，计数在下一行，标题、说明、终验状态、入口依次出现。首屏可读到第二项，两种布局均未看到文字遮挡或侧向截断。

[桌面截图](gallery-desktop.png) · [手机截图](gallery-mobile.png)

## 复验命令

在批次目录执行以下命令，环境需要 Python 3、Playwright、`/usr/bin/chromium` 和本机回环 HTTP。命令会更新两张截图。

```bash
python3 gallery.py
python3 gallery.py --check
python3 - <<'BROWSER_TEST'
from datetime import datetime, timezone
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import platform
from importlib.metadata import version
import threading
from urllib.parse import urlsplit, quote, unquote
from playwright.sync_api import sync_playwright

batch = Path.cwd()
root = batch.parents[2]
evidence = batch / "evidence"
docs = [json.loads(path.read_text()) for path in sorted((batch / "briefs").glob("P??.json"))]
expected = {d["slot"]: d for d in docs}
delivery = json.loads((batch / "delivery.json").read_text())["projects"]
assert len(expected) == 16 and set(expected) == set(delivery)

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def copyfile(self, source, target):
        # Browser contexts may close a media stream immediately after the playback assertion.
        try:
            super().copyfile(source, target)
        except (BrokenPipeError, ConnectionResetError):
            pass

output = []
def record(line):
    output.append(line)
    print(line)

def slots(page):
    return page.locator("article:visible .slot").evaluate_all("xs => xs.map(x=>x.firstChild.textContent)")

def category(page, value):
    page.locator("#type").select_option(value)
    shown = sorted(k for k in expected if expected[k]["category"] == value)
    assert slots(page) == shown
    assert page.locator("#count").inner_text() == f"{len(shown)} 项"
    return shown

def loaded(page):
    page.wait_for_function("document.querySelector('.film img').naturalWidth > 0")
    page.evaluate("document.fonts.ready")
    assert slots(page) == list(expected)
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")

def compare_status(page):
    for article in page.locator("article").all():
        slot = article.locator(".slot").evaluate("x => x.firstChild.textContent")
        meta = json.loads((root / expected[slot]["directory"] / "project.json").read_text())
        record = delivery[slot]
        folder = expected[slot]["directory"]
        assert meta["project_id"] == record["project_id"] and record["directory"] == folder
        assert article.locator(".state").inner_text() == meta["status"] == record["status_zh"]
        article.locator("summary").click()
        assert article.locator("code").is_visible()
        assert article.locator("code").inner_text() == meta["run"] == record["run"], slot
        article.locator("summary").click()
        assert meta["demo"] == record["demo"]
        source = article.get_by_role("link",name="源码",exact=True)
        assert source.get_attribute("href") == "https://github.com/juglanshutao-sudo/codex-random/tree/main/" + quote(folder)
        assert (root / folder / "project.json").is_file()
        review = article.get_by_role("link",name="评审",exact=True)
        assert (batch / unquote(review.get_attribute("href"))).resolve() == (batch / record["review_path"]).resolve()
        entry = article.locator("nav a").first.get_attribute("href")
        primary = "index.html" if (root/folder/"index.html").is_file() else meta["demo"]
        if slot == "P10":
            primary = "print/field-book.pdf"
        assert (batch / unquote(entry)).resolve() == (root / folder / primary).resolve()

with ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(root))) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    url = origin + "/" + str((batch / "gallery.html").relative_to(root))
    with pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"]) as browser:
        record(f"{platform.platform()} | Python {platform.python_version()} | Playwright {version('playwright')}")
        record(f"UTC {datetime.now(timezone.utc).isoformat(timespec='seconds')} | Chromium {browser.version}")
        desktop = browser.new_context(viewport={"width":1280,"height":900},locale="zh-CN",device_scale_factor=1)
        page = desktop.new_page()
        errors = []
        page.on("pageerror",lambda error: errors.append(str(error)))
        assert page.goto(url).status == 200
        loaded(page)
        compare_status(page)
        page.evaluate("document.activeElement.blur(); window.scrollTo(0,0)")
        record("16 个源码 URL 与 main 的项目目录逐一匹配，16 个实际入口、评审、运行命令、最终状态和交付清单一致。")
        page.screenshot(path=evidence/"gallery-desktop.png")
        groups = {v: category(page,v) for v in page.locator("#type option").evaluate_all("els => els.map(x=>x.value).filter(Boolean)")}
        record("类别及逐项槽位：" + json.dumps(groups,ensure_ascii=False))
        page.locator("#type").select_option("")
        search = page.get_by_role("searchbox")
        search.focus()
        assert search.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineStyle !== 'none'")
        search.fill("  p11  ")
        assert slots(page) == ["P11"]
        search.fill("没有这个作品-no-match")
        assert page.locator("#empty").is_visible() and slots(page) == []
        search.fill("")
        first = page.locator("article").first
        summary = first.locator("summary")
        summary.focus()
        page.keyboard.press("Enter")
        assert first.locator("details code").is_visible()
        assert first.locator("code").inner_text().strip()
        page.keyboard.press("Enter")
        assert not first.locator("details code").is_visible()
        local_links = page.locator("a[href],img[src]").evaluate_all("els => els.map(e=>({label:e.textContent.trim()||e.alt,url:e.href||e.src})).filter(x=>new URL(x.url).origin===location.origin)")
        for link in local_links:
            response = desktop.request.head(link["url"])
            assert response.status == 200, (link,response.status)
            assert int(response.headers["content-length"]) > 0, link
        record(f"桌面 1280×900：16 项身份与项目状态逐条一致，全部 {len(local_links)} 个本地展示、运行说明、评审和媒体目标 HTTP 200、有内容；键盘焦点/运行方法折叠、小写槽位及空搜索通过。")
        with page.expect_navigation() as video_nav:
            page.locator(".film").click()
        assert video_nav.value and video_nav.value.status == 200
        page.wait_for_function("document.querySelector('video')?.readyState>=2",timeout=20000)
        film = page.locator("video")
        film.evaluate("v=>{v.muted=true;return v.play()}")
        page.wait_for_function("document.querySelector('video').currentTime>0.3",timeout=8000)
        info = film.evaluate("v=>[v.videoWidth,v.videoHeight,v.duration,v.currentTime]")
        assert all(v > 0 for v in info)
        record(f"桌面点剧照进入实际 MP4 并播放：{info[0]}×{info[1]}，时长 {info[2]:.2f}s，观察到播放进度 {info[3]:.2f}s。")
        assert not errors, errors
        desktop.close()
        mobile = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,locale="zh-CN")
        phone = mobile.new_page()
        phone.on("pageerror",lambda error: errors.append(str(error)))
        assert phone.goto(url).status == 200
        loaded(phone)
        assert phone.evaluate("navigator.maxTouchPoints > 0")
        phone.screenshot(path=evidence/"gallery-mobile.png")
        assert category(phone,"B") == ["P09","P10"]
        phone.locator("#search").tap()
        phone.locator("#search").fill("引球")
        assert slots(phone) == ["P09"]
        with phone.expect_navigation() as game_nav:
            phone.get_by_role("link",name="打开作品",exact=True).tap()
        assert game_nav.value and game_nav.value.status == 200
        assert "pioneer-lawn" in urlsplit(phone.url).path
        assert phone.get_by_role("heading",name="下一门的引球").is_visible()
        phone.locator("#rules").tap()
        assert phone.locator("dialog#manual").is_visible()
        phone.get_by_role("button",name="回到草场").tap()
        assert not phone.locator("dialog#manual").is_visible()
        record("手机 390×844（真实 Chromium 触摸上下文）：筛游戏 2 项，叠加“引球”只余 P09；点开游戏、打开并关闭球场手册成功。两种尺寸均无水平溢出。")
        assert not errors, errors
        record("页面脚本异常：0。")
        mobile.close()
for filename in ("gallery.html","evidence/gallery-desktop.png","evidence/gallery-mobile.png"):
    record(f"SHA-256 {sha256((batch/filename).read_bytes()).hexdigest()}  {filename}")

BROWSER_TEST
```
