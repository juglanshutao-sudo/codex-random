"""Build the self-contained double-click edition using only the Python standard library."""
import base64
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
def read(name):
    return (ROOT / name).read_text(encoding="utf-8")

def bundle():
    parts = []
    # All imports are local, static one-line declarations, in dependency order here.
    for name in ["engine.mjs", "art.mjs", "language.mjs", "game.mjs"]:
        source = [line.removeprefix("export ") for line in read(name).splitlines()
                  if not line.startswith("import ")]
        parts.append("\n".join(source))
    script = "<script>(()=>{\n'use strict';\n" + "\n".join(parts) + "\n})();</script>"
    grain = base64.b64encode((ROOT/"grain.svg").read_bytes()).decode("ascii")
    css = read("style.css").replace('url("grain.svg")', f'url("data:image/svg+xml;base64,{grain}")')
    html = read("index.html").replace('<link href="style.css" rel="stylesheet">', "<style>"+css+"</style>")
    return html.replace('<script type="module" src="game.mjs"></script>', script)

if __name__=="__main__":
    folder=ROOT/"downloads"
    folder.mkdir(exist_ok=True)
    destination=folder/"kiln-shelf-offline.zip"
    guide="""窑架 / Kiln Shelf

解压后用现代浏览器打开 Kiln-Shelf.html。图形、样式和游戏均已内嵌，可断网游玩。
若浏览器策略限制打开本地 HTML，在解压目录运行 python -m http.server 8015 --bind 127.0.0.1，
再打开 http://127.0.0.1:8015/Kiln-Shelf.html。浏览器按所在位置保存进度。

点击“玩法”可查看完整中文规则。点选陶片后顺转或翻面。让每条接缝符文一致，
并按各片的右边读横行、下边读纵列，依序匹配烧制单。点烧制单的行列可展开实读对照。
R 顺转、F 翻面、Z 撤销。顶部 English 可切换语言。

Extract the ZIP and open Kiln-Shelf.html in a modern browser. All graphics, code and styles
are embedded. Select English at the top for the full game and playing guide. If local HTML
is restricted, use the local Python server command and URL above. Each browser origin stores
its own shelf progress. The six shelves are fixed puzzles. See LICENSE for reuse terms.
"""
    with ZipFile(destination,"w") as archive:
        for name, content in [("Kiln-Shelf.html",bundle()),("START.txt",guide),("LICENSE",read("LICENSE"))]:
            item=ZipInfo(name,date_time=(2026,12,2,0,0,0))
            item.compress_type=ZIP_DEFLATED
            item.external_attr=0o100644<<16
            archive.writestr(item,content.encode("utf-8"))
    print(destination.name,destination.stat().st_size)
