# 发布入口实跑

测试提交 `321a1f93a7759a59a7974384f42eb1a3559f9639`。任务由 `/root/release_smoke` 执行。Linux x86_64、Python 3.12.14、Chromium 156.0.8078.79。按登记表逐个运行 `git archive <提交>:<项目目录>`，每项解压到单独目录。执行时当前工作目录均为该项目根，项目文件、样例和默认参数来自该归档。

16 条 project.json 的 run 命令均可启动。8 条计算或音频命令从新目录返回 0；8 个网页入口依原端口启动服务，在 1280 × 800 的新浏览器上下文打开 demo，等待网络空闲、读取可见界面并截图，随后关闭浏览器和该服务。各项目的深入验收与互动用例可在[作品目录](gallery.md)逐项查阅。

| 项目 | 运行命令 | 打开的演示 | 实际结果 |
|---|---|---|---|
| P01 | `python experiment.py --config example.json --out results` | [evidence/joint_residuals.png](../../../contact-pulse--b32bae--p01/evidence/joint_residuals.png) | 新建 results/，输出 18 份非空数据和图。与所附图逐字节复核。 PNG 解码为 1600 × 1280。 |
| P02 | `python tach.py examples/equal.json` | [evidence/rates.png](../../../residue-tach--b32bae--p02/evidence/rates.png) | 返回 tied_peaks，等价速度为 −0.45、−0.20、0.05、0.30。 PNG 解码为 1696 × 704。 |
| P03 | `python -B plates.py examples/spatial.json --batches examples/spatial.csv --output report.json` | [evidence/spatial-risk.png](../../../retest-plates--b32bae--p03/evidence/spatial-risk.png) | 新建 report.json，含原序掩码、条件重排和独立分布。等距样本 48/48 超板。 PNG 解码为 1508 × 870。 |
| P04 | `python -B run.py row 0.89` | [evidence/wall_effect.png](../../../tube-fall--b32bae--p04/evidence/wall_effect.png) | 输入 0.89 命中 strong 组，报告给出 k=130.6154 和公开几何的直径比 0.890625。 PNG 解码为 1680 × 855。 |
| P05 | `python3 floor.py compare fixtures/zlib/old.json fixtures/zlib/next.json` | [evidence/v3/package.txt](../../../symbol-floor--b32bae--p05/evidence/v3/package.txt) | zlib 两个构建的最低版本从 1:1.2.0 升为 1:1.2.13.dfsg；演示文本另有两个同名插件的整包结果。 |
| P06 | `python3 -B quorum.py compare evidence/update-before.json evidence/update-after.json 2026-11-02T16:30:00Z` | [evidence/update-strict.json](../../../quorum-window--b32bae--p06/evidence/update-strict.json) | 新严格状态中 B 阻挡，16:30 UTC 改为 16:45 UTC。stdout 与所附严格策略 JSON 字节相同。 |
| P07 | `python desk.py review examples/transcription.cif --vary a b` | [examples/transcription.cif](../../../cell-volume-desk--b32bae--p07/examples/transcription.cif) | 实际解析所附 CIF 的 compound_2 数据块，两项检查均为 A。印刷 s.u. 要求的相关系数超出可行域。 |
| P08 | `python -m http.server 48108 --bind 127.0.0.1` | [index.html](../../../edition-number-proof--b32bae--p08/index.html) | HTTP 200；页面「封底书号校样 · Edition Proof」，17 个可见操作控件。 |
| P09 | `python -m http.server 48109 --bind 127.0.0.1` | [index.html](../../../bobbin-backtrack--b32bae--p09/index.html) | HTTP 200；页面「拆到哪一针 · 梭芯工作坊」，14 个可见操作控件。 |
| P10 | `python -m http.server 48110 --bind 127.0.0.1` | [index.html](../../../support-score--b32bae--p10/index.html) | HTTP 200；页面「支撑谱 · 单人舞谱工作台」，22 个可见操作控件。 |
| P11 | `python -m http.server 48111 --bind 127.0.0.1` | [index.html](../../../chord-verdict--b32bae--p11/index.html) | HTTP 200；页面「合键裁决 · QMK 时序工作台」，24 个可见操作控件。 |
| P12 | `python -m http.server 48112 --bind 127.0.0.1` | [index.html](../../../third-star--b32bae--p12/index.html) | HTTP 200；页面「第三颗星 · 等高度圈球面实验台」，14 个可见操作控件。 |
| P13 | `python -m http.server 48113 --bind 127.0.0.1` | [index.html](../../../debt-district--b32bae--p13/index.html) | HTTP 200；页面「借还街区 · Debt District」，15 个可见操作控件。 |
| P14 | `python aperture.py render examples/triptych.json my-edition` | [demo/triptych.wav](../../../empty-aperture--b32bae--p14/demo/triptych.wav) | 新建 my-edition/。新编 WAV 与示例逐字节相等。解码 1,748,571 帧、48 kHz、16-bit、双声道。 |
| P15 | `python -m http.server 48115 --bind 127.0.0.1` | [index.html](../../../cellular-lantern--b32bae--p15/index.html) | HTTP 200；页面「Plica Studio · Lantern workshop」，15 个可见操作控件。 |
| P16 | `python -m http.server 48116 --bind 127.0.0.1` | [index.html](../../../cord-accounts--b32bae--p16/index.html) | HTTP 200；页面「绳结账房 · 数值型 Khipu 观测台」，12 个可见操作控件。 |

八个网页首屏实际请求均在各自回环服务内完成，页面脚本异常数为 0。HTTP 日志与控制台另记录六个浏览器自动发起的标签图标请求返回 404，路径均为 `/favicon.ico`，项目为 P08、P11、P12、P13、P15、P16。页面源码显式加载的脚本、样式和图片均正常。

计算项目借用本机 README 列出的已安装依赖，包括 Python 科学计算库、GNU binutils 与 dpkg。本次验证覆盖当前机器对干净源码的启动和演示读取。音频检查解码与采样一致性；关卡玩法、打印物理尺寸和几何证明等由各项目的独立评审核实。
