# 翻页沟通册 · Board Route

把辅助与替代沟通（AAC）应用导出的 OBZ 板组编成离线纸册。原网格的手指位置保留下来，跳转键印目标页。已做好的 [中文示例 PDF](artifacts/verified/daybook.pdf)、[交互版](artifacts/daybook/book.html) 和 [词汇路径表](artifacts/daybook/index.tsv) 可直接打开。

![横向纸册首页，饮食与活动键均有目标页码](artifacts/verified/paper.png)

## 导入、找词、打印

在此目录用 Python 3.10 或更高版本执行。生成器仅用标准库。选择新输出目录；同一目录中的 book.html、word-index.html、index.tsv、audit.tsv 会被覆盖。打包的图片随 HTML 一起携带。

```sh
python board_route.py build examples/daybook.obz /tmp/my-board-book
python board_route.py find /tmp/my-board-book/index.tsv 水
```

```text
4 张可达板 / 5 张源板 · 17 个可见键 · 7 条诊断
第 01 页 第 1 行第 1 列 饮食 → 第 02 页 第 2 行第 2 列 水
第 01 页 第 1 行第 1 列 饮食 → 第 02 页 第 1 行第 1 列 饮品 → 第 04 页 第 2 行第 2 列 水
2 条路径
```

在浏览器打开输出目录中的 book.html。输入词或按钮的发音文本找键；点击结果后焦点移到该格。坐标从 1 起计，先行后列。示例第二条路径表示从第一页左上角按“饮食”，到第二页左上角按“饮品”，在第四页第二行第二列找到“水”。选择“打印全册”，以 A4 横向、100% 比例、关闭浏览器页眉页脚打印，按顺序装订。板组改变时重新导入整册。

## 如何核对

- index.tsv 每个可见键一行，含显示词、发音文本、板名、页码、行列、按键次数与完整路径。相同文字可能对应不同位置和说法。广度优先遍历仅走可见跳转键，等长路径按各板的行、列顺序优先；“按键次数”包含最后选中的键。
- audit.tsv 的 board_id、row、column 指向源板和键。missing_link 是断链，missing_file 是 manifest 宣称的文件缺失，unreachable 是有文件但从根板无法抵达。cycle 指深度优先遍历遇到的回边，返回首页也会计入；每个可达板仍只印一次。板级记录以 (0,0) 表示。
- 缺图保留文字，缺名键标明“名称待核实”，空格和隐藏格在原位留空。未提供名称的图形需要当事人确认。无法执行的设备动作记入审计。纸本没有语音、动态按钮或设备命令。
- 支持 open-board-0.1 的 OBF 和 OBZ。根板由 manifest.root 的包内路径定位。图片支持 PNG、JPEG、GIF 的内嵌数据与包内路径；远程图片、SVG 和其它格式不加载。按 64 MiB、4096 个包成员、单板 20×20 格限定输入规模。极密网格和超长词须检查打印样张。本册保留格位与可识别的底色，未实现厂商自定样式。

[问题清单](artifacts/daybook/audit.tsv) · [桌面实拍](artifacts/verified/desktop.png) · [手机实拍](artifacts/verified/mobile.png) · [查词状态](artifacts/verified/search.png)

## 来源、实验与复验

OpenAAC 的 MIT 许可上游测试包 links.obz 提供三张真实格式板，其中“green”位于第三页第二行第一列。下载时锁定提交 9a143b485904293c995fcc8c28d7bbf6a018c2b5，原包 SHA-256 为 e6450a3f93482a22f19b2a8a791547f0e1d8d7a3aa5e7d554c660d4db1a28afa。其格式与词项来自上游测试，不含任何使用者记录。中文 daybook.obz 是本项目构造的教学夹具，八种图形由 examples/make_demo.py 绘制。[来源与许可](examples/upstream/LICENSE) · [上游测试包](https://github.com/open-aac/obf/blob/9a143b485904293c995fcc8c28d7bbf6a018c2b5/spec/samples/links.obz) · [三种参照与四种界面取舍](docs/brief.md)

V0 在两份输入上验证映射、格序、最短路和回环，记录于 [核心验证](artifacts/v0.txt)。V1 增加单文件 HTML、检索、跳页、诊断与 A4 PDF；逐页检查 7 页、34 格的 DOM、页名、PDF 页数、键盘跳转、原图解码、空搜索和手机宽度。打开首页 PDF 渲染和三种界面截图检查过中文显示、卡片边界、翻页数字。尚未进行真人试用或实物打印。

```sh
python board_route.py build examples/upstream/links.obz /tmp/upstream-book
python board_route.py find /tmp/upstream-book/index.tsv green
# 以下仅用于重新生成验收制品，需要系统 Chromium
python -m pip install playwright pymupdf pillow
python examples/make_demo.py
python checks/verify.py /tmp/board-route-verification
```

```text
3 张可达板 / 3 张源板 · 6 个可见键 · 0 条诊断
第 01 页 第 2 行第 2 列 colors → 第 03 页 第 2 行第 1 列 green
1 条路径
Chromium 156.0.8078.79 offline: 7 boards, 34 slots, PDF pagination, images, keyboard, empty search, 390px layout OK
```

验证程序把生成的 HTML 字节送入 Chromium 本地拦截的文档请求，使用离线上下文，再将打印 PDF 重新加载、抽取每页板名并栅格化首页。若 Chromium 不在 PATH，可设 CHROMIUM 指向可执行文件。日常导入和查词无需浏览器自动化环境。

## V2 纸本定位与输入核查

查词路径的每一步同时给出纸页、行和列。搜索“公园”会在 CLI 和网页结果显示“目标页缺失”，方便在翻册前确认该键。第 02 页的“苹果”在第 1 行第 2 列，可与纸样核对。页眉页码和翻页键标签在常规格数提升到 15pt，密集页的键标签会按格数缩小。[第 2 页样张](artifacts/verified/paper-2.png) · [第 4 页样张](artifacts/verified/paper-4.png)

新增的索引列 kind 区分说词、翻页和断链。旧索引仍可查词，重新导入即可取得状态标记。图片嵌入前检查基本容器边界，截断 GIF 回退文字并进审计；受损的内部压缩数据仍可能需要人工查看。含模板标记的词项可原样打印。验证使用可解码 GIF、只有六字节的 GIF、无图键、两个特殊标签和非对角格，另核对了两份 PDF 及五幅屏幕和纸样。[复验输出](artifacts/v2-verify.txt)

## 带着词汇索引找纸上的键

build 同时生成可单独打印的 word-index.html，按词项的 Unicode 顺序排列，同词优先列出较短路径；每条包含目的板、按键次数、可用的发音文本和从首页出发的步骤。先打印横向沟通页，再用“打印词汇索引”纵向打印随册附页。附页独立装订，不会改变沟通页码。示例的 17 个词键分布在两页，逐一从打印 PDF 抽取并复核，每条路径在同一页完整出现。未做实物装订试用。[可印索引](artifacts/daybook/word-index.html) · [示例 PDF](artifacts/verified/word-index.pdf) · [V3 验证](artifacts/v3-verify.txt)

`board_route.py`、两个 HTML 模板、中文教学夹具及其八种图形均为本项目原创。当前仓库未为这些原创文件列出单独的再分发许可。上游 MIT 文本适用于前述 OpenAAC 材料，导入自己的沟通板时，图标、照片和词汇材料沿用其各自授权。
