# P10 冻结版本独立终验

2026-12-03 UTC，审查者 /root/p09。**通过本次验收。** 冻结提交为 `1c42ba0ee82b985f91357c71bc625c695b3eaeec`，提交根树为 `3a3108ff235604486908e3e53d1a7633b75bf0cc`，P10 子树为 `1479ce534bc0e3e2e40a4b7764e744ba080ed299`。通过 Python 只读展开该提交对象及子树到新临时目录，逐对象校验 SHA-1，运行前六个产品文件通过 V3 SHA-256 清单。测试的页面、导入器、字体和算法均取自该副本。浏览器为 Chromium 156.0.8078.79。

## 从干净项目根运行

~~~sh
sha256sum -c evidence/v3/source.sha256
node tests/geometry.js
python tests/revision3.py /tmp/uc-p10-final/v3
python tests/revision2.py /tmp/uc-p10-final/v2
python reviews/recheck.py /tmp/uc-p10-final/own
~~~

1. V1 的 42 汉字副题现右止于 450.00003，右上标签起于 499.31647，纸面界限是 600。另检查 6 字拉丁、72 字混排、80 字中文副题，预览与打开下载的 SVG 均在可用边界内。分页符粘贴后显示为换行；可见正文、TXT、工程 JSON、刷新、SVG 描述一致。独立二孔探针对 157 个字素的字格做实际边界检查，通过。
2. 在 1360×900 桌面与 390×844 触屏各导入一篇两孔自定义稿，稿中有 CRLF、空行、家庭 ZWJ 表情和组合附标。逐段实点、跳至原文并读取 textarea 的真实选区。右读 15 段，8 次在同一行向左跨孔；左读 16 段，9 次在同一行向右跨孔。两端共核对 62 段。每段均与排好字的 SVG 文字以及原稿选区相符。无段时翻页、定位及印刷导出正确禁用。
3. 在两个设备配置上分别下载印刷 SVG、另换预设，再从文件对话框重开该 SVG，重新下载工程 JSON。两孔顶点、先后读序、题名、字行设置和含规范化换行的全文逐项相等。桌面、手机生成的二孔样张文件 SHA-256 同为 `923feff6c95388eb682ede426425fdc88b0f7233018fd4bfb9d4a444eab65db7`，重开导出的 JSON 同为 `86874e2301bcba21c47477b0c06fb2d7a113e2e7d3178772de039fda79d17e13`。平面 SVG 缺少工程信息和 SVG 嵌入残缺工程信息均被拒绝，原稿仍在。
4. 实际复看本次干净副本生成的桌面和手机校样图，当前段轮廓可见，下方给出下一段跨孔方向。桌面截图 SHA-256 为 `17ef84223b151cabaf1867b76607f5789ecb78f8b32845fb2a07d6191ed9fc2b`，手机为 `e520ff261091b4b6493db4c431ddbd7f78846d2f7036d451321980e458428f94`。手机正文编辑与整幅校样仍需纵向切换；已实测当前状态旁的往返按钮能返回原滚动位置。

核验范围为 Chromium 的横排字素与上述有效和无效输入。未检查实体印刷、Safari、Android 系统输入法，亦未对所有允许的多边形或所有字体做穷举。

## 独立逐段探针

下面的脚本可单独保存为 `sweep.py`，从干净项目根运行 `python sweep.py . /tmp/uc-p10-final/sweep`。需 Python Playwright、Chromium 与回环静态服务权限。这里保留命令、输入和断言，以便再验输出 SHA-256。

~~~python
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json,threading,shutil,sys
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
sv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=sv.serve_forever,daemon=True).start()
def rect(a,b,c,d):return [[a,b],[c,b],[c,d],[a,d]]
body=('几片水光，👨‍👩‍👧 é 徘徊。'*4+'\r\n\r\n')*2+'风停在🎏叶间。'
normalized=body.replace('\r\n','\n')
start={'format':'vessel-poem/1','title':'两道门','subtitle':'雨后的山谷'*8,'text':body,'polys':[rect(5,5,470,345),rect(111,13,158,205),rect(257,13,319,211)],'size':16,'leading':2,'order':'right'}
def imp(p,name,body):
 p.click('#files');p.locator('#file-input').set_input_files({'name':name,'mimeType':'image/svg+xml' if name.endswith('.svg') else 'application/json','buffer':body});p.wait_for_function('!document.querySelector("dialog").open')
with sync_playwright() as w:
 browser=w.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 for mobile in (False,True):
  ctx=browser.new_context(is_mobile=mobile,has_touch=mobile,viewport={'width':390 if mobile else 1360,'height':844 if mobile else 900})
  p=ctx.new_page();p.goto(f'http://127.0.0.1:{sv.server_port}')
  imp(p,'start.json',json.dumps(start,ensure_ascii=False).encode())
  assert p.input_value('#poem')==normalized
  def press(id):
   q=p.locator('#'+id);(q.tap if mobile else q.click)()
  press('reading')
  for order in ('right','left'):
   p.select_option('#order',order)
   p.locator('text[data-run="0"] tspan').first.click()
   parts=[];xs=[];rowY=[];directed=0
   while True:
    idx=len(parts);el=p.locator(f'text[data-run="{idx}"]')
    y=el.get_attribute('y');x=float(el.locator('tspan').first.get_attribute('x'))
    if rowY and y==rowY[-1]:
     assert (x<xs[-1])==(order=='right');directed+=1
    rowY.append(y);xs.append(x)
    val=el.text_content();assert val==p.locator('#segment-text').text_content()
    press('to-source')
    selected=p.locator('#poem').evaluate('e=>e.value.slice(e.selectionStart,e.selectionEnd)')
    assert selected==val,(selected,val)
    parts.append(val)
    if p.locator('#next').is_disabled():break
    press('next')
   assert ''.join(parts)==normalized.replace('\n','') and directed>0
   print(mobile,order,'runs',len(parts),'same-band transitions',directed,'all exact selections')
  with p.expect_download() as d:press('export')
  path=out/f'sweep-{mobile}.svg';d.value.save_as(path)
  p.select_option('#preset','1');imp(p,'saved.svg',path.read_bytes())
  assert p.input_value('#poem')==normalized and p.input_value('#order')=='left'
  press('files')
  with p.expect_download() as j:press('save')
  f=out/f'sweep-{mobile}.json';j.value.save_as(f);assert json.loads(f.read_text())=={**start,'text':normalized,'order':'left'}
  p.locator('dialog [aria-label="关闭"]').click()
  imp(p,'bad.svg','<svg xmlns="http://www.w3.org/2000/svg"><metadata id="vessel-project">{"format":"vessel-poem/1"}</metadata></svg>'.encode())
  assert '失败' in p.locator('#notice').inner_text() and p.input_value('#poem')==normalized
  p.fill('#poem','');assert p.locator('#export').is_disabled()
  if p.locator('#reading').get_attribute('aria-pressed')!='true':press('reading')
  assert p.locator('#to-source').is_disabled();assert p.locator('#next').is_disabled()
  print(mobile,'reopened in editor, JSON shape and settings equal; invalid metadata preserves work; zero runs disabled.')
  ctx.close()
 browser.close()
sv.shutdown()
~~~
