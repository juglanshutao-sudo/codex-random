# 双作品独立回放

从包目录运行下列命令。第一个参数是含两个作品目录的仓库根，第二个参数是新目录或空目录。回放只从仓库读取产品文件，打开本地回环 HTTP 服务，在 Chromium 中分别操作 1440px 和 390px 视口。两项都成功时，终端会分别打印两次 passed。

```sh
python replay.py /path/to/batch-repo /path/to/empty-output
```

运行需要 Python 3.10+、Python Playwright、Chromium、Poppler 的 pdftotext 及可显示中文的字体。可通过 CHROMIUM 环境变量指定浏览器可执行文件。未指定时，脚本先查找系统 chromium 或 google-chrome，再使用 Playwright 安装的 Chromium。

| 作品与终验版本 | 自创原稿 | 已回放的代表输出 |
|---|---|---|
| P15 Rolling Quill，`624af27bb32bc08cfeb719116c96f3b8cb11091d` | [Thread of salt](inputs/thread-of-salt.json)，12×8 毫米矩形、两色三笔、三圈 | [分色 ZIP](expected/thread-of-salt-plates.zip) 和 [带版序的可编辑稿](expected/thread-of-salt-print-order.json) |
| P16 Last Words，`8c6801e4fe5e89235cabdcd2153ec7ec93df083d` | [Moon echo](inputs/moon-echo.json)，四句中英稿，含两个 echo | [改后母稿](expected/moon-echo-revised.json)、[双读文本](expected/moon-echo-both.txt) 和 [A4 PDF](expected/moon-echo.pdf) |

P15 先比对净稿与下载 SVG 的画幅、路径和笔宽，再检查版序、用笔、四角十字位置、包内文件和 JSON 重开。P16 通过界面创作并比对原稿，插词、换行、手动交换两个 echo，再重开改后稿件，检查正文、分节、标点、双读文本和 PDF。还会检查中间删词、按原行位迁移及完整撤销。

[实际回放日志](expected/replay.log) 记录两个视口的结果。PDF 验证使用纸面文字，ZIP 验证读取各成员；生成文件的封装时间可能随机器改变。复验范围为数字出图和打印文件。
