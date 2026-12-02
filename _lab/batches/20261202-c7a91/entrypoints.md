# 16 个项目的独立入口实测

2026-12-02 UTC，核查者为本批创意候选研究代理。完整启动通过 **16/16**。九个命令行入口均以退出码 0 结束；七个网页入口均在本地 Chromium 中完成加载。具体业务测试、移动端操作和独立修正复验见各项目的审查记录。

复测材料取自提交 `c8edbc156f1ef22f1cca4c8525506e328ed6493f`。用 `git archive` 提取该提交中本批 16 个项目到新的临时目录后重新执行；源代码和示例均来自这份归档。下表给出每个项目目录在该提交的 Git 树短哈希，链接指向仓库内的使用说明。

## 命令行项目

从各项目根目录运行表中命令。命令来自对应 project.json 的 run 字段；实测将输出路径换成各自全新的临时目录，保留所有其他业务参数。需科学计算库的项目按各自 README 和 requirements.txt 安装依赖。这里使用 Linux x86-64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、threadpoolctl 3.6.0。运行时使用单线程 OpenBLAS。P01、P03、P04 输出了 Fontconfig 的只读字体缓存提示，三个项目均完成运行并写出可解码的 PNG。

| 项目 / Git 树 | 运行命令 | 本次实际输出 |
|---|---|---|
| [P01 迹估计的预算账本](../../../trace-budget--c7a91--p01/README.md) · `dbc666244851` | `python run.py --out reproduced` | trials.csv 有 3,072 条试验，另有 summary.json 和双图 crossover.png。 |
| [P02 迁移分布的覆盖率](../../../coverage-shift--c7a91--p02/README.md) · `e39b4b62b5b6` | `python study.py run --out my-study` | blocks.csv 有 1,600 条模拟块记录，生成 report.json 和 coverage.png。 |
| [P03 路径平均的控制变量](../../../asian-control--c7a91--p03/README.md) · `ac3da99ea2d8` | `python -B bounded_study.py --out my-bounded` | trials.csv 有 2,048 条试验，独立参考表 512 行，可达压力表 4 行，另有诊断图和汇总。 |
| [P04 拟随机积分的坐标次序](../../../digit-order--c7a91--p04/README.md) · `b5808bf029e9` | `python study.py run --out reproduction` | trials.csv 有 2,048 条记录，statistics.csv 有 24 行，且生成 Markdown 报告、图和清单。 |
| [P05 口述影像留白排程](../../../description-gap--c7a91--p05/README.md) · `beda3fd36aa6` | `python run.py evidence/voice/map.json --protect demo/dialogue.vtt --protect demo/sound.vtt --out my-session` | 排入 6 条口述，权重合计 43，生成含六行记录的录制表以及 WebVTT、JSON 与排程单。 |
| [P06 公交服务日变动账](../../../service-delta--c7a91--p06/README.md) · `57fe0e0166fb` | `python service_delta.py examples/before examples/after.zip --start 2026-12-24 --end 2026-12-27 --out my-report` | 运行原创 GTFS 样例，得到 4 条发车差异、5 行分组汇总、4 行覆盖区间和 2 条输入诊断。 |
| [P07 角色排练分本](../../../cue-parts--c7a91--p07/README.md) · `eefe96292ea5` | `python cueparts.py build examples/quay.xml --role ines --out ines-part` | 从 The Last Ferry 得到 Inès Vale 的三场排练分本；生成 7,339 字节 HTML 与 4,280 字节接词 JSON。 |
| [P08 变星观测空档图](../../../phase-watch--c7a91--p08/README.md) · `aae3c214bf3a` | `python3 phase_watch.py examples/sesar-1013184.txt --target 'S82 1013184' --basis JD --epoch 2453640.791375469104 --period 0.614318300907 --out run/stripe82` | 读取 S82 1013184 的 291 条观测，生成同样 291 行的 TSV、相位空档 JSON 和五波段 SVG。 |
| [P15 填字交叉审计](../../../cross-slot--c7a91--p15/README.md) · `4573bf283bc5` | `python3 cross_slot.py examples/harbor.json --solve 200 --slot 1A` | 标准输出显示 6 个词槽、9 个交叉，精确搜索使用 2/200 个节点；输出 CAT / ORE / DEN 和 1A 的逐格删词理由。 |

## 浏览器项目

下载或克隆完整项目目录。在该目录运行表中的本地服务器命令，浏览器访问相应回环地址。GitHub 的 HTML 文件链接进入源码查看页；这里的实测使用本地 HTTP 服务。各端口按项目单独启动即可。

复测用 Python 静态服务器在回环地址为固定归档提供文件，Playwright 1.62.0 驱动 Debian Chromium 156.0.8078.79 逐个进入项目根路径，等待 networkidle。记录稳定首页的标签页标题、可见 button 数、未处理页面错误和 HTTP 状态码 ≥ 400 的响应。下列七页的后两项计数均为 0。可见按钮包含工具栏及作品本身的按钮式控件。

| 项目 / Git 树 | 启动命令及本地地址 | 浏览器实见标题 | 可见按钮 |
|---|---|---|---:|
| [P09 信号墩 · Signal Tricks](../../../signal-tricks--c7a91--p09/README.md) · `13bdecce8107` | `python -m http.server 8090 --bind 127.0.0.1` · `http://127.0.0.1:8090/` | Signal Tricks • Coastal Signal Office | 11 |
| [P10 端口回环 · Switchyard Loops](../../../switchyard-loops--c7a91--p10/README.md) · `84558d151521` | `python3 -m http.server 8080 --bind 127.0.0.1` · `http://127.0.0.1:8080/` | Switchyard Loops · Channel Works | 13 |
| [P11 逆生图谱 · Reverse Rule Atlas](../../../reverse-rule-atlas--c7a91--p11/README.md) · `d2a1993c5704` | `python -m http.server 8000 --bind 127.0.0.1` · `http://127.0.0.1:8000/` | Reverse Rule Atlas · Print studio | 25 |
| [P12 格签收藏柜 · Notch Cabinet](../../../notch-cabinet--c7a91--p12/README.md) · `54f18efe46be` | `python3 -m http.server 8080 --bind 127.0.0.1` · `http://127.0.0.1:8080/` | Notch Cabinet — Pattern workbench | 106 |
| [P13 恒星转盘](../../../sidereal-wheel--c7a91--p13/README.md) · `3cf961cb0f1b` | `python -m http.server 8013 --bind 127.0.0.1` · `http://127.0.0.1:8013/` | 恒星转盘 · Sidereal Wheel | 5 |
| [P14 同色异谱灯箱 · Metamer Lamp](../../../metamer-lamp--c7a91--p14/README.md) · `105ec3918ba6` | `python -m http.server 8014 --bind 127.0.0.1` · `http://127.0.0.1:8014/` | 同色异谱灯箱 · Metamer Lamp | 8 |
| [P16 辫渡 · Braid Ferry](../../../braid-ferry--c7a91--p16/README.md) · `ee2d7f29fafa` | `python3 -m http.server 8080 --bind 127.0.0.1` · `http://127.0.0.1:8080/` | Braid Ferry · Crossing room | 12 |

## 展示和证据文件

逐个解析 16 份 project.json，检查 README 中指向相对文件的内联链接、入口文件、元数据列出的证据及演示目标。项目证据文件均存在且非空，证据中的 PNG 可解码、JSON 可解析。P10 README 有一个指向本批 Codex Designer 方法笔记的跨项目资料链接；它在完整仓库存在，单独下载 P10 时仍可正常运行游戏。

人工查看了已选图版与 PDF 第一页，包括 P01–P04 的数值实验图、P07 的角色分本、P08 的五波段观测图、P09/P10 的游戏画面、P11 的双向印样、P12 的纹理审计、P13 的星盘印张和 P14 的光谱贡献界面。P05/P06/P15 的演示是可直接读的排程、发车差异和填字求解输出。P16 在受测版本的 evidence 中已有桌面、移动端与回放画面。
