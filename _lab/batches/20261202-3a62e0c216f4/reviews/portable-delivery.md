# P01–P16 交付可移植性复核

2026-12-03，复核人 `/root/art_scout`。P01–P13 使用移出工作树的临时副本，P14–P16 使用提交 `9823da6b20b4f1ecb6606ecffebba2fca1a4f46b` 的 Git 归档。各项目在自己的目录启动，清空 PYTHONPATH，写入使用新的输出位置。42 条入口、复演或测试命令全部退出 0。运行环境是 Linux、Python 3.12.14，使用已安装的运行库。此检查验证目录迁移与文件可用性；最低 Python 版本、其他操作系统上的安装、真人演奏及实体印刷另有各自的验证范围。

| 作品 | 实际运行的入口或复演 | 依赖与可用实物 |
|---|---|---|
| P01 | `replay_trial.py --trial 20`、`alias_probe.py inspect` 并漏采第 49 个观测 | NumPy。已解出 NPZ 中所有数组，打开频窗图；重绘使用 Matplotlib。 |
| P02 | `demo.py --out replay`、`conditioning.py --out replay` | Python 标准库。15 案例主实验及坐标平移复演均能写入新位置。 |
| P03 | `bitbank.py examples/pulses.json`、`audit.py examples/pulses.json reference` | 标准库。打开首达分布图；重绘使用 Matplotlib。 |
| P04 | `valley.py demo/pulses.json`、`extension.py --help` | NumPy、SciPy。实际展开两份 gzip CSV，主结果 8,998 行、宽度实验 21,594 行，均扣除表头。本次未重跑长时模拟。 |
| P05 | `demo.py`、`operations_demo.py` | POSIX、标准库含 SQLite。使用随附两个样袋完成签收、结案及导出。 |
| P06 | 普通 `recall` 补印和 `edition` 两印次换版 | 用随附 PDF、配方和旧／新印件重建两份工单。Python 依赖见 requirements.txt，换版额外使用系统 Ghostscript。 |
| P07 | `fallout.py` 的自编快照、GNU Hello 双版本及过期复数案例，均用 `--gate report` | 随附解析器可离线。官方 Hello 样本含 COPYING，解析器含单独 MIT 许可。可选 MO 编译对照需要 GNU msgfmt；本次环境 PATH 中没有该命令。 |
| P08 | `ripple.py demo/before/wordlist.json demo/after/wordlist.json -o my-audit.json` | 标准库。离线示例生成报告；重建完整外部 Allen Bai 数据实验需按 README 先获取固定修订。 |
| P09 | `node tests/rules.js --variants`、`python tests/browser.py` | 游戏使用本地 HTML、CSS 与 JavaScript。浏览器检查在隔离的静态来源通过桌面和触屏操作；该检查使用 Playwright 及 Linux 固定路径的 Chromium。 |
| P10 | `tube.py perform score.json my-take`、`evidence/stem_check.py demo` | NumPy、SciPy、Pillow、FFmpeg。新生成完整组曲和图谱，分轨核对通过。中文重绘另用 Noto Sans CJK。 |
| P11 | `foley.py scores/seated.json --out my-first-take`、`measure.py` | NumPy、SciPy、ReportLab。新生成可排练的纸谱与声音。附两套 PDF、WAV 和 FLAC。 |
| P12 | `letters.py show examples/south-bank.json`、`replay_rehearsal.py new-rehearsal` | 标准库编辑，PyMuPDF 出版，Pillow 生成缩略图。实际生成改稿对读版；核对的项目源码与发布验收指向提交 6d476e63e 的版本一致。 |
| P13 | `demo.py`、`ribbon.py verify evidence/itinerary.json --source examples/disjoint.json --plan examples/itinerary.json` | 标准库。多步记录可用随附原图和计划交叉验证。 |
| P14 | 对 assignment 和 sparse-rank18 两例分别运行 `grove.py compare`，保存文件，再以 `grove.py replay` 核验；运行单测 | 标准库。两种证书重放成功，13 项测试通过。 |
| P15 | `demo.py`、`canopy.py impact`、两次 `canopy.py apply`（第二次加 `--reverse`），运行单测 | 标准库。直接比较返回的顶点集与无向边集，四边形完全还原，13 项测试通过。 |
| P16 | 第 5 步重放、保存前 5 步、绑定负载核验快照、续跑第 6 步、`mix.py compare` 并令写价为 2，运行单测 | 标准库。快照和混合成本均可从归档内输入复演，15 项测试通过。 |

**文件完整性。** 在运行可能产生新文件的命令之前逐页栅格化 21 份 PDF，验证 15 张 PNG 的数据完整性，并用 FFmpeg 将 5 个 FLAC 和 1 个 WAV 解码到末尾。以上媒体全部成功。在提交 `9823da6b20b4f1ecb6606ecffebba2fca1a4f46b` 的 16 个项目归档内解码全部 155 个 JSON 及一份 JSONL 的每一行。扫描项目文档及网页所得 399 个本地链接／资源目标全部存在，其中 67 个链接进入相邻的批次评审目录。将完整批次离线移动时应保留作品目录和同级 `_lab` 的相对位置。单独复制作品仍能运行表中命令。

**参照与迭代。** 16 项均保留了说明借鉴范围的来源、原型证据，以及从 V0 到 V3 的变更。P04 在 README 的“研究根据与来源”和“迭代”两节解释四项研究与实现的关系，EXTENSION.md 记录扩展设计及测量。P07 在 REFERENCES.md 给出上游工具、发行包、许可与哈希，ITERATIONS.md 按版本记录重复索引和旧译文案例。P09 的文件名为小写 references.md，设计比较在 evidence/design.md，四版记录在 README 的表格中。P14 对照 TATA 教材及 VATA 工具说明；P15 区分模块分解的公开算法、Sage 与本项目的重建证书；P16 对照原论文、后移删除示例及 robin-map 源码。其余各项目的 REFERENCES.md 和 ITERATIONS.md 可按本地文件名找到。本次确认引文归属和项目用法；在线资料复查详见各专业评审。

**发布时核对。** P04、P09 的 README 已将当前复核状态与已签发的验收页对齐。P09 的 Linux 浏览器验证路径和 P10 的中文重绘字体已在各自 README 明示。P10 的 Noto 对“倒雨三章”给出四个不同字形；本机 DejaVu 回退对这四个字给出同一个缺字图形，因此阅读发行件可直接取用随附 PNG。
