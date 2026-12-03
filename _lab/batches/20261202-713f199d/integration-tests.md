# 713f199d 批次集成前独立运行

2026-12-03 UTC，评审人 /root/ledger。16 个项目的主要测试均通过，共执行 23 个不同的项目命令。12 个项目使用 Python unittest，共 122 个测试用例。其余 4 项使用项目自带的 CLI、输出读回和浏览器验收。

P01–P15 取样时的交付分支头为 `f7bc419c9d166c084e6096869642feff6d19afed`，P16 源码冻结时的分支头为 `c032bdcec7f8c72a5521fe2cff764c5e84373033`。每项先完整复制到本机 /tmp 的独立目录，校验源文件摘要后，从该项目副本运行下表命令。所有临时产物均留在副本。环境为 Linux、CPython 3.12.14、Node.js 24.22.3、Chromium 156.0.8078.79。

## 命令与观察

| 项目 | 从项目目录运行的命令 | 实际结果 |
|---|---|---|
| P01 · reservoir-step | `python3 -B -m unittest discover -v` | 7 项通过，含精确临界比、步间洪峰和整套 CLI 输出。 |
| P02 · lag-contamination | `python3 -B -m unittest discover -v` | 7 项通过，含舍入后的点对、两种评分目标及整剖面重抽。 |
| P03 · fold-compass | `python3 -B -m unittest discover -v` | 10 项通过，含偏转方向、端点平局、整站重抽和复合旋转。 |
| P04 · capacity-limit | `python3 -B -m unittest discover -v` | 7 项通过，含最后相邻浮点、温度分辨率和热流网格加密。 |
| P05 · traverse-witness | `python3 -B -m unittest discover -v` | 10 项通过，含环路证词、基变换和实测删除判据。 |
| P06 · discriminant-desk | `python3 -B -m unittest discover -v` | 7 项通过，含类枚举、行列式为一的变换、管道证书和错误 JSON。 |
| P07 · glif-correspondence | `python3 -B -m unittest discover -v` | 9 项通过，含轮廓置换、重复轮廓、开放路径及歧义复核。 |
| P08 · score-awake | `python3 -B -m unittest discover -v` | 28 项通过，含返回与跳转、多个出口、尾声和索引往返。 |
| P09 · duplex-proof | `python3 -B test_proof.py` | 7 项通过，含双面分页、标定档、图像套排与并发输出保护。 |
| P10 · gap-jump | `node tests/rules.cjs`<br>`python3 -B tests/compare.py`<br>`python3 -B tests/browser.py` | 三种棋盘规则通过。36 盘共 1043 个可达位置与参照一致，80 个残局的胜者及距离均吻合。桌面和移动 Chromium 体验通过。 |
| P11 · powder-cartoon | `node check.cjs`<br>`python3 -B evidence/check.py` | 三组原创图样通过颗粒密度、重复性及导出核查。浏览器跑三模式、三图样、四项参数、五次下载和导入，页面错误为零。 |
| P12 · twine-disc | `python3 -B verify.py --out output --evidence check-run` | 三页 PDF 的切圆直径 94 mm，校准尺均为 50 mm。成片为 1104×640 H.264，24 fps、360 帧、15 秒，可解码。 |
| P13 · open-string-atlas | `python3 -B atlas.py examples/crosswind.json --out rebuilt`<br>`python3 -B studies/readback.py examples/crosswind.json rebuilt`<br>`python3 -B studies/constraints.py`<br>`python3 -B studies/rebuild.py` | 两套定弦均读回 15 个事件、28 个弦音、两份 MusicXML 及 174545 个 PCM 样本。约束反例、重建、并发发布和修改保护通过。 |
| P14 · unimodular-ledger | `python3 -B -m unittest discover -v` | 13 项通过，含矩形/退化情形、整数基与证书复核。 |
| P15 · forbidden-orders | `python3 -B -m unittest discover -v` | 11 项通过，含三阶禁用模式的 64 个基、四阶单模式和混合基。 |
| P16 · last-block | `python3 -B verify.py`<br>`python3 -B check_viewer.py` | 6 项通过。独立读回四张 SVG，1453632 格中重复切除与深度重建错误均为零。桌面和移动 Chromium 定位、镜像及链接通过，页面错误为零。 |

P10 和 P11 的 Chromium 首跑在创建回环 HTTP 套接字时收到操作系统权限错误。为本机浏览器测试启用网络权限后，以同一副本和同一命令重跑，两项均退出 0。P16 的浏览器核查也使用本机回环 HTTP。此次没有计入专用性能基准、实际打印或线下试用。

## 可核对的实现摘要

每个摘要覆盖该次复制的 .py、.js、.cjs、.html、.css 文件，排除目录名 output、demo、examples 和 __pycache__。按项目内相对路径排序，每个条目依次输入 UTF-8 路径、一个 NUL 字节和文件内容的 32 字节 SHA-256，再对整串取 SHA-256。项目目录外层和文档元数据不参与摘要。

| 项目 | 文件数 | SHA-256 |
|---|---:|---|
| P01 | 4 | `e8e86ab5cc54fa4044a3ead3c161988af3107bf2d9af5b714a6282ff41446d55` |
| P02 | 5 | `479b12333f2cb49236a0c1b90d285bd99c3c2c40dbd42ff1a61749b8734be343` |
| P03 | 7 | `934800b16d761039e6305a2ddad3bcefa0fdb780331fe1dd24e4a113de5fbd22` |
| P04 | 5 | `7581bd349039951abc4356b11a26319ea85ca0cb54bf056146ce50974ab0ccc5` |
| P05 | 3 | `4594afcb138ce81071e97f49f20454cb5405ea8b177964be19d82727e597c83b` |
| P06 | 6 | `11854fc233d4ddc908ab482a9fda7c1e0c43c5d1814404f87cfce5e7c83a86c9` |
| P07 | 11 | `83ac0b6322cb183a965c5b0d04aec4873063e75c361698f09689d593e40b5b8c` |
| P08 | 3 | `5c6b015cbc80a7d55141ce96d0a7845e81ceaffba53c377d22a786c6ae763644` |
| P09 | 5 | `cc1452b8137bd0d45661855965143f2d70fba51a461387abd5a9e6daa6027d11` |
| P10 | 8 | `c9f37aa069b008e6ca72b327c9f264b266a717ab6c3f3d134a84e32a727a3bc1` |
| P11 | 11 | `343e908345c777a54eb27a25e58125d84992ed1ee8cef92a1a734e30df28fff2` |
| P12 | 4 | `18a900904489c2a767c3e5b28611bb9757a180d126175f3a468a67ac5e685601` |
| P13 | 11 | `424114c6e82e38bf88dcf1ff83ac23dacec6eeccaaa193a35ed8dba6aee30944` |
| P14 | 6 | `9835ee62690731daef8c18619084beaef2c719360562c0f004a28de9daeadf6d` |
| P15 | 4 | `18fd7e9e3379a3674b0ee248e60ea46c75eea6d3defbf5f5f949554f825903cf` |
| P16 | 10 | `af7fb53de6d8e2c4bedc065a17ac9ca6e2634ca0b441141b797403bf6a37bf01` |

## P16 六页图册与最终回归追加复验

2026-12-03 UTC，/root/ledger 从 `2fa9c84037c6f40d1e067064c587c85999deafc3` 的 P16 项目树 `8154aa680c52fab967b887275b103aff9b54e45c` 恢复临时副本。副本起初没有 output 目录。在项目根运行下列命令，正常入口生成了全套版画图像和 1,339,528 字节的图册。

```sh
python3 -B build.py edition
python3 -B verify.py
pdfinfo -box output/folio.pdf
pdfimages -list output/folio.pdf
```

PDF 共 6 页，每一页均为横向 A4，媒体框为 842 × 595.5 pt。每页含一张 1684 × 1191、144 ppi 的 RGB 彩图。PyMuPDF 以 72 dpi 逐页解码，新生成图册的全部六页像素均与该提交保存的 PDF 逐字节一致。六页缩略图经人工逐页核看，封面可见鹭鸟三联画，随后四页依次呈现稻黄、陶红、汊青、夜墨的印刷和镜像版面，末页呈现压力试验及喙部套印放大图。本次核查未作实物打印。

随后核对封版 `84f3c8f1359cbc755e055ae59010b8dfde06b1c7` 的 P16 项目树 `dc78e0e889b8ca18608ffc8081c74dcbf53011b5`。相对图册提交，项目内改动限于 verify.py 与证据 JSON。将最终 verify.py 提取到同一临时副本，在刚生成的成品上重跑 `python3 -B verify.py`，7 项全部通过。新增回归验证可选的孤立格合并保留锁定格。四份 SVG 的 1,453,632 格读回仍有零处重复刻除、零处深度重建错误。按上表同一算法计算的最终 10 文件实现 SHA-256 为 `ca14df8b59958246a6b04b140a17c9853b857c45c70ce95cf98cfc057763acc3`。以 P16 最新七项计，整批 unittest 共 123 项。
