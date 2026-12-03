# 16 项发行包抽查

2026-12-03，独立打包巡检。核对版本为 `7f2c2229c44780b6abe4df0422a863400ec8c28e`。检查对象仅为本批 P01–P16 的项目目录和批次记录。本次核查交付物能否打开、依赖是否交代、典型程序能否从干净目录使用。各项目算法、产品和视觉的独立评审见本批 `reviews/`。

## 文件、图表与数据来源

- 读取 16 份 README，根据每份文档所在目录解析全部 203 处本地 Markdown 链接。另查 HTML 中 19 处本地 src、href、poster 和 CSS 的 1 处 url，全部存在。P15 重导样纸后重查，阶段记录链接亦有效。登记有 65 个外部 Markdown 链接，此次未逐一联网验证。
- 在 16 个项目范围执行 `git ls-files -- <16 个目录>`，核查时共 414 个跟踪文件，未跟踪缓存、嵌套 Git 或虚拟环境。目录树中无符号链接。源码未引用其他项目或作者工作区的绝对路径。P11、P12 的浏览器验收脚本使用 Linux 的 `/usr/bin/chromium`，在该环境实跑。P03、P12 说明中的 /tmp 是验证输出目录。
- Pillow 对 29 张 PNG、12 张 WebP 逐张执行 `Image.open(...).load()`。用 `ffmpeg -nostdin -v error -xerror -i FILE -f null -` 完整解码 14 个 WebM、1 个 MP4、15 个 WAV。另用 XML 解析 3 个 SVG，Inkscape 渲染 P12 字层及 P15 两张绳图。9 份 NPZ 均通过 ZIP CRC 检查，4 份 gzip 解压至尾，80 份 JSON、2 份 JSONL 可读。
- 实际打开 P01 的 1404×1014 热图和校准曲线、P02 的 1767×837 方差比和命中数图、P04 的 1584×828 教学热图。刻度、样本量、图例和列标题可读。P03 三张带行列名称的分数胜率表可直接在 Markdown 中查阅。P15 终稿用 `pdftoppm -r 85 -png FILE PREFIX` 渲染指挥卡一页与舞步图谱三页，逐页检查中文、方位、绳色和换页，没有空页或文字截断。
- P05 随附 BACON 的 CC0 摘录，P06 给出 NOAA IGRA 美国站观测的发布机构、数据集 DOI、原始档案和提取法。P08 明列 Argo GDAC、CC BY 4.0、原始文件及派生字段。对上述五份 TSV、TXT、NC 重新计算 SHA-256，均与随附记录相符。P07 将 Maryland 的 PDS4 功能测试产品与科学观测区分，并随附上游许可证。P12 字体目录及 SVG 中均有授权信息，WOFF 可读出 Noto Sans CJK SC 的 3,969 个 cmap 字符。P15 声明 PDF 使用 Noto CJK 的 OFL 子集。研究模拟数据及原创画面、音色、谱例和教材分别标明自制，参考文献另列。

## 实际运行的代表入口

所有写入、浏览器下载和重建均在 /tmp 独立副本完成。使用 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0、Matplotlib 3.10.8、Node 24.22.3、Chromium 156。下列命令从相应项目目录运行，Python 禁用字节码缓存。

| 项目 | 命令 | 核对结果 |
| --- | --- | --- |
| P01 | `python -B exact_null.py --n 96 --k 8 --run evidence/main` | 保守条件误报概率 0.00002167017948。可重放案例，11 项单测通过。 |
| P02 | `python -B run.py report evidence/study`、`python -B orientation.py --grid 16 --rect .5 .015625 --angles 0 30 45 60 90` | 可重开汇总，30° 与 60° 比值均约 0.07851。6 项单测通过。 |
| P03 | `python -B race.py HHTT HTHH --horizon 12` | 输出与 length-four-window.json 逐字段相同。8 项单测通过。 |
| P04 | `python -B windows.py 2 124 --sample data/a2-n10000.json`、`python -B experiments/windows_check.py` | 9,998 个窗中命中 970 次，可复核 567 个双位概率。 |
| P05 | `python -B explain.py samples/scenario-report id:archive fulltext 2024-02-01` | 返回样例报告的当日覆盖变化及源行。11 项单测通过。 |
| P06 | `python -B sonde.py samples/corpus-christi-20260101-00.txt --include-knots` | 读出 371 层，首次确认 14,764 m，与站报差 0 m。15 项单测通过。 |
| P07 | `python -B fieldcut.py verify fixtures/test_group_fields.xml sample/last-corners` | 四个样本均与原实体匹配；另跑 archive_check.py，检出改写结果和实体。可选 pds4_tools 上游对照此次未重跑。 |
| P08 | `python -B isobars.py compare samples/D6902766_001.nc samples/D6902766_002.nc --levels 1 10 100 500 2000` | 全份输出与 evidence/comparison.json 逐字段相同。12 项单测通过。 |
| P09 | `node tests/diagnosis.cjs`、`python -B tests/browser.py` | 桌面四幕、恢复、回放、小屏三类失手、选择性重试均通过。 |
| P10 | `python -B tests/browser.py`、`python -B tests/multitab.py` | 三卷各三个结局、小屏证据操作、同槽冲突两稿保留和旧存档迁移均通过。 |
| P11 | `node tests/turns.cjs`、`python -B tests/listening.py` | 独听有非零 PCM，重开后独听与还原合奏的音频均可复现。 |
| P12 | `python -B tools/verify.py --out /tmp/88ba-package-lvnq3cdh/balloon-out` | 实际完成键鼠操作、三类告警及修复、重开、RTL/LTR、SVG、PNG 和移动布局检查。 |
| P13 | `python -B verify_audio.py examples/repaired --repaired`、`python -B verify_choices.py` | 音频为 16 kHz、110,000 帧。三个修订谱重开后均回到 1/1，完整比较包可按字节再生成。 |
| P14 | `python -B replay.py samples/max-recovery.json` | 逐帧核查 13 步恢复，另有 10 项单测通过。 |
| P15 | `python -B stage.py check examples/dance.json`、`python -B stage.py solve 1/2` | 七步复演终值 0/1。独立从 1/2 重建 R、S、S，终稿 8 项单测通过。 |
| P16 | `python -B gallery.py run examples/triangle.json --json`、`python -B verify_orders.py` | 重开三角题卡。四至七幅逐号验证通过，40! 的末项可直接取用。 |

巡检结束时，已运行的本地发布入口、媒体解码及随附数据签名均通过。四个浏览器项目使用回环端口运行。结论覆盖自动化交互和离线归档，未组织用户或课堂现场验证。
