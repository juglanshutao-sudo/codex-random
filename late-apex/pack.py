"""Create the small, self-contained download using only the Python standard library."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
FILES = (
    "index.html", "style.css", "engine.js", "map.js", "app.js", "car.svg",
    "mark.svg", "fonts/display.woff2", "fonts/timing.woff2", "fonts/OFL.txt",
)
START = """晚刹 · Late Apex

在此文件所在目录打开终端，执行
    python3 -m http.server 3000 --bind 127.0.0.1
浏览器打开 http://127.0.0.1:3000/ 。运行时所有资源均在本包内。
下次使用相同浏览器、地址与端口可接续走线。

拖动弯道编号点，点击“对跑一圈”。刷新前后的草稿和完赛最佳按赛道分别保存。
字体 Barlow Condensed 的许可在 fonts/OFL.txt。
源码、模型和验收记录见 https://github.com/juglanshutao-sudo/codex-random/tree/main/late-apex
"""


def build():
    target = ROOT / "late-apex.zip"
    temporary = target.with_suffix(".zip.tmp")
    with ZipFile(temporary, "w") as archive:
        def add(name, data):
            info = ZipInfo("late-apex/" + name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)

        for name in FILES:
            add(name, (ROOT / name).read_bytes())
        add("开始体验.txt", START.encode("utf-8"))
    temporary.replace(target)
    print(f"{target.name}: {target.stat().st_size:,} bytes")


if __name__ == "__main__":
    build()
