# 批次 20261201-33f78d6c 用户入口验收

2026-12-02 在 Linux x86-64 上从独立临时副本运行了 13 个非网页项目的 README 示例。以 `722e4f3bb74f312665a2923fa11c85f82f216f00` 的 Git 归档逐文件核对副本，P12 的新增日历入口另外从该归档重跑。16 份 README 中的 170 个本地 Markdown 链接均可找到目标。13 个入口成功，3 个离线包的完整性和散列均通过核对。

实测环境为 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、SQLite 3.53.1 和系统 tzdata 2026c。P01、P02 使用 NumPy，P02 可选绘图使用 Matplotlib，P15 合成使用 NumPy 和 SciPy。P05 写出使用支持硬链接的本地目录，P12 使用系统 IANA 时区库。复验时请进入对应项目的可写副本，并为输出选择新目录或文件。

## 命令行与音频

下表给出实际执行的代表命令。故意损坏的示例以符合说明的诊断和退出码验收。

| 槽位 | 从项目目录运行 | 实际结果 |
|---|---|---|
| P01 Pulse Sieve | `python pulse.py examples/nightly.csv`，`python pulse.py examples/jittered.csv --spectrum spectrum.csv`，`python pulse.py examples/half_day_lattice.csv` | 浮均值法在整日例给出 5 个并列峰，在扰动例唯一恢复 0.65 周/日，半日格点例返回 0.72 和 1.28 两峰。 |
| P02 Stencil Wind | `python wind.py run --shape hat --speed -1 --cells 127 --cfl 0.7 --phase 0.25 --time 0.413 --out my-run` | 生成剖面和指标。75 步抵达终点，迎风与 minmod 的平均绝对误差分别为 0.04418 和 0.02045。 |
| P03 Clock Orchard | `python clock_orchard.py fit example.csv --method ts --query-s 35`，以 `--method ols` 重跑 | 同一组 5 个标记，TS 给出 35.1264 秒，OLS 给出 35.1364 秒。 |
| P04 Strata Draw | `python strata_draw.py run --seed 20261201 --reps 1200 --out results/my-run`，`python check.py results/my-run` | 48 格、57,600 次抽样，逐行检查通过。再次执行 `summarize --out results/my-run`，五个产物均与随附全量结果逐字节一致。 |
| P05 Runfold | `python3 runfold.py apply examples/reel.wav examples/reviewed.json checked.wav > checked.receipt.json`，`python3 runfold.py verify checked.wav checked.receipt.json --source examples/reel.wav` | 先检查、导出和比较原标记，再写出及复核。ID 12 从 8000 移至 8200 帧，ID 44 获得标签 Room tone。整文件、音频和源文件三项均通过。 |
| P06 Sheet Provenance | `python3 sheet_provenance.py trace examples/palmer/observations.zip 2008 2`，`python3 sheet_provenance.py restore examples/palmer/observations.zip 2008 recovered.tsv` | 第 2 条记录定位到原表第 2 行，体重 3500 g。原表恢复后逐字节一致。另完成 verify、export、assemble，新包校验通过，三季共 344 条。 |
| P07 Spine Walk | `python spine_walk.py examples/childrens-literature.epub --entry 5`，`python examples/editor_roundtrip.py examples/childrens-literature.epub broken.epub` | 正常条目定位到第三个 spine 位置。损坏副本第 2 项报 MISSING_ID 并退出 1。按 README 修复后 22/22 条目录可达，错误和待验证项均为 0。 |
| P08 Plural Press | `python3 plural_press.py examples/git-de.po`，`python3 plural_press.py examples/review.po`，`python3 plural_press.py --include-fuzzy --json examples/review.po > review.json` | Git 德语样本 6 段译文通过。练习文件第 13、19 行给出两条诊断并退出 1。包含 fuzzy 时解析得三条 JSON 诊断。 |
| P11 Tag Loom | `python tools/demo.py ./desk-demo`，`python loom.py ./desk-demo/desk.sqlite show memo-047`，`python loom.py ./desk-demo/desk.sqlite queue` | 导入 6 单，重开后可读 memo-047 的人工改派。新训练库从 109 条增至 110 条，4 单待处理。 |
| P12 Interval Choir | `python choir.py examples/fall.json`，`python choir.py examples/spring.json --format json -o spring-report.json`，`python choir.py examples/fall.json --calendar relay:1 -o shifts.ics` | 秋季文本与样本逐字节一致，固定组合两个 75 分钟窗口，轮班连续 150 分钟。春季跨跳时窗口为 3600 秒。日历导出 fixed:2 含 1 个事件，relay:1 含 3 个事件。 |
| P13 Unspool VM | `python3 unspool.py examples/countdown.us --input 3 --script examples/countdown.session`，`python3 unspool.py examples/register.us --input 20 --input -7 --run` | 首例 9 行 JSON 与随附实录逐字节一致，重放至步 32 输出 [3,2,1]。第二例输出 [13]。除零示例在 PC 2 报错并退出 2。 |
| P15 Vowel Glass | `python vowel_glass.py examples/after-the-kiln.vgs takes/first`，`python compare.py examples/after-the-kiln.vgs examples/after-the-kiln-bright.vgs .34 1.32 takes/compare` | 主作 8.960 秒、215,040 帧，A/B 试听 2.260 秒、54,240 帧。两件成品均为单声道 24 kHz PCM16，FFmpeg 全长解码成功；重渲染的 WAV 都与随附成品逐字节一致，主作的轨迹 CSV 也一致。 |
| P16 Quill Sort | `python3 quill_sort.py examples/events.jsonl quill-priority.jsonl --key priority --type integer --run-records 1 --fan-in 2` | 5 条、5 个初始游程、3 趟归并。一级记录的 offset 仍按 212、214 排列，二级按 211、215 排列。完整输出与随附样本逐字节一致。 |

P15 运行成品时可直接用 PCM WAV 播放器打开 `performance/voice.wav` 或 `audition/audition.wav`。本次通过解码、帧数、非零信号和逐字节重渲染检查入口。

## 浏览器离线包

对以下三个 `offline.zip` 均重新读取完整 ZIP、校验各成员 CRC 并确认根目录存在 `index.html`。其 SHA-256 与主线程 Chromium 156.0.8078.79 实操记录一致。复验时解压到空目录，运行 `python -m http.server 8000 --bind 127.0.0.1`，在浏览器中打开 `http://127.0.0.1:8000/`。

| 槽位 | 离线包 SHA-256 | 主线程实操记录中的结果 |
|---|---|---|
| P09 Fault Garden | `52b6dfaaa01161e4ced1ba9a594bf6245d4f6d8fee2e4509177e1539da24bf81` | 释放冲击，页面显示全部晶芽已醒、保护林完好。 |
| P10 Bridgecut Studio | `5b09d080f4ecbfa60a1ed8f783d5243bcd03d81ab44a1120fa0b86b5a995e75f` | 工作台导出「夜航蛾.svg」。 |
| P14 Shadow Quorum | `1ecce1141fe8af9c75637b9ba7ee655279ceb4972c40cc31889fdc6043c25c5c` | 页面给出青席应在 B3 的推演，领地为朱 16、青 18。 |

本记录覆盖读者入口、离线成品及示例链路。各项目的算法、研究结论、使用边界和修订情况另见各自独立终审。
