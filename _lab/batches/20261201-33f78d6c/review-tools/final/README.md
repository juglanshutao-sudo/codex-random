# 终评复验附件

`raw/` 保存评审当时产生的小型结果，`probes/` 保存评审编写的核对程序。通过 [replay.py](replay.py) 可以从任意路径读取冻结项目，在新目录运行核对，并保留该次的 stdout、stderr 和产物。项目目录的 `reviews/*-final.md` 记录评审发现、适用范围和判定。

## 从冻结源码运行

以下示例只需 Git、Linux 和 Python 3.11+。从发布仓库的根目录执行；源码导出目录、复验结果目录均可自行命名。

```sh
review_tools="$PWD/_lab/batches/20261201-33f78d6c/review-tools/final"
review_dir="$(mktemp -d)"
mkdir "$review_dir/source"
git archive 2ce0309049e4d7a5d1b131e93d36c7a95de855a1 unspool-vm--33f78d6c--p13 | tar -x -C "$review_dir/source"
python3 -B "$review_tools/replay.py" P13 --repo "$review_dir/source" --out "$review_dir/replay"
cat "$review_dir/replay/system13.log"
```

`--repo` 接受包含项目目录的检出或解包根目录。每次使用新的 `--out` 路径，父目录需已存在。入口在工作目录内创建符号链接，项目源码只读。回放原始断言时不要设置 `PYTHONOPTIMIZE`。终评使用 Python 3.12.14。研究核算需 NumPy 2.3.5 和 SciPy 1.17.0。视觉核对另需 Pillow、Playwright 的 Python 包、Chromium 和本机回环 HTTP，原读数来自 Chromium 156.0.8078.79。可用 `--chromium /path/to/chromium` 指定浏览器。系统测试 P15 需要 FFmpeg，P16 使用 Linux 文件描述符限制。

## 按项目查找

下表列出项目审查时的 Git 提交前缀。脚本路径均相对 `probes/`，原始输出相对 `raw/`。研究项目报告记录了重建全部数据集的项目命令；此处的脚本读取冻结树内、已由评审重新生成并逐字节核对的表，执行其独立数值核算。

| 项目 | 冻结提交 | 复验内容及主要附件 |
| --- | --- | --- |
| P01 Pulse Sieve | `dc7f2869` | `method.py p01` 用独立 Fourier/SciPy 检查 496 对峰、六张配对表和极大尺度输入。`P01-lattice.json`、`P01-paired_counts.csv` 保存当时的格点及计数输出。 |
| P02 Stencil Wind | `dc7f2869` | `method.py p02` 对 55 个条件独立推进 LW/upwind，核查奇数网格与平局。`P02-stress_summary.json` 保存当时的实验汇总。 |
| P03 Clock Orchard | `dc7f2869` | `method.py p03` 验证固定污染位置与 390 次拟合。`P03-summary.json` 保存当时主实验输出。 |
| P04 Strata Draw | `dc7f2869` | `method.py p04` 用有理数枚举 625 个状态并核对 5000 次抽样和二项区间。`P04-binary_risk.csv`、`P04-miss_intervals.csv` 保存原表。 |
| P05 Runfold | `a188229d` | `check05.py` 使用真实录音、ffprobe、24 位 PCM 与零／非零循环反例，检查写入失败和交接回执。`out05.txt`、`suite05.txt`。 |
| P06 Sheet Provenance | `a188229d` | `check06.py` 重建混合换行三表、查超长字段、检查破坏归档和 V1 读取。`out06.txt`、`suite06.txt`。 |
| P07 Spine Walk | `a92f6771` | `prepare07.py` 重建四个旧反例，`system07.py` 独立遍历 22 个 XML 定位，检查同名条目及损坏／修复路径。`final_probe07.txt`。 |
| P08 Plural Press | `22dd32bc` | `system08.py` 用 GNU msgfmt、完整德语目录和五个小型 PO 回归用例对比宏、行号和单复数规则。`final_probe08.txt`。 |
| P09 Fault Garden | `a085c522` | `visual_review.py` 操作触屏预判、退回可解位置及终局。`P09.json`。 |
| P10 Bridgecut Studio | `a92f6771` | `visual_review.py` 测量横纵向触控缩放、宽度与连通分量，`visual_diag.py` 核查 45° 导出轮廓的 141 条截面。`P10.json`、`P10-diag.json`。 |
| P11 Tag Loom | `a92f6771` | `check11.py` 核对无词元确认记录、留组评估、旧库及训练导出的复原。`out11.txt`、`suite11.txt`。 |
| P12 Interval Choir | `722e4f3b` | `check12.py` 用独立分钟网格、UTC 日历解析、特殊时区及 96 人样本查窗口和名单。`out12.txt`、`suite12.txt`、`measure12.json`。 |
| P13 Unspool VM | `2ce03090` | `system13.py` 核对回溯／重放的 11 个位置、同值事件与失败操作后的状态。`final_probe13.txt`。 |
| P14 Shadow Quorum | `a92f6771` | `visual_review.py` 用独立回溯计票和连通分组核对棋盘末手应对。`P14.json`。 |
| P15 Vowel Glass | `4e2cd8f2` | `system15.py` 用 FFmpeg 解码、分数时刻与淡入淡出计算比较每个 PCM 样本。`final_probe15.txt`、`p15-v3-*.json`。 |
| P16 Quill Sort | `a92f6771` | `system16.py` 测试低描述符限额、继承描述符、合并预算和稳定序，自行计算活跃记录字节峰值。`final_probe16.txt`。 |

P01–P04 的精简表是当时实验程序的输出，独立复算数值在评审报告及 `method.py` 的复跑日志中。P05/06/11/12 的 `suite*.txt` 是项目测试输出，`out*.txt` 是独立场景的输出。为避免绑定到原机器，归档的日志中分别用 `<RUN>`、`<V1>` 标注一次性工作目录和 V1 工作目录。浏览器 JSON 保留实际控件文字、数值和浏览器版本。P12 的 `measure12.json` 是当时的三次计时，复跑时性能数值会随机器变化。

## 有历史或外部输入的核对

- **P05** 将原始 ZIP 传给 `--markers-zip`，本机需有 `ffprobe`。入口核对 SHA-256 后再读。现场录音由上游保管。[BWF MetaEdit #107 原始附件](https://github.com/MediaArea/BWFMetaEdit/files/5538229/FADGIMarkerFiles.zip)
- **P06 和 P11** 在另一个空目录导出对应的 V1 项目，然后加上 `--v1-root "$review_dir/v1"`。P06 使用 `2500e5f3` 的 `sheet-provenance--33f78d6c--p06`，P11 使用 `855d0383` 的 `tag-loom--33f78d6c--p11`。入口先运行原 V1 流程，生成历史格式的 ZIP 或 SQLite/JSONL，再运行最终版核验。历史独立日志记录当时生成的样本，回放会产生新的时间戳。
- **P08** 安装 GNU gettext-tools（当时为 0.23.1），确保 `msgfmt` 在 PATH 中，下载完整 `po/de.po` 并传给 `--de-po`。入口固定原始文件 SHA-256。五个独立构造的小型单复数/宏用例保存在 `inputs/`。[Git v2.49.0 完整德语 PO](https://raw.githubusercontent.com/git/git/v2.49.0/po/de.po)
- **P07/P12/P15** 使用各自冻结树的公开样例或生成器。P07 在工作目录重新制作 EPUB 变体，P12 通过 `measure.py` 重建 4429 条可用时段，P15 在工作目录临时渲染配音。P12 的 V1 计时另可在运行 `measure.py` 时传 `--baseline`，指向提交 `009d1f23` 中的 `choir.py`。
- **P16** 的 21 行小型 JSONL 来自冻结点 `2e0f3776` 当时可见的提交标题，未携带本机 Git 对象或身份字段。入口恢复当时交替的 LF/CRLF 和最后一条无换行，核对完整 SHA-256；其余 79 条变长记录由原探针生成。

例如在 P06 的 V3 源码已导出的情况下，可以这样生成 V1 输入并复跑。

```sh
mkdir "$review_dir/v1"
git archive 2500e5f3 sheet-provenance--33f78d6c--p06 | tar -x -C "$review_dir/v1"
python3 -B "$review_tools/replay.py" P06 --repo "$review_dir/source" --v1-root "$review_dir/v1" --out "$review_dir/replay-06"
```

附件整理时只调整了数据定位、临时输出位置、浏览器及工具路径。核算公式、交互步骤和核心断言沿用终评脚本。各项目最终的独立评审认定及边界以对应的项目报告为准。

## 入口核验

整理时将以上冻结提交分别解包到更名的空源码目录，以 Python 3.12.14 启动全部 16 个槽位。16 个入口均退出 0；P06 与 P11 使用各自 V1 的独立解包，P05 与 P08 使用固定散列的上游文件。三项 Chromium 回放在允许回环端口的环境复跑通过，P10 包括独立斜切测量。所有此次生成的测试目录均已清理。此项检查验证附件的可移植性，历史原始读数保存在 `raw/`。
