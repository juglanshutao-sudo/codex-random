# 八个项目的独立发布复验

2026-12-02 UTC，评审者 `/root/release_audit`。P01–P06、P11、P12 的功能和研究结论在各自声明范围内通过。取出的共同代码版本为 `aacad43e2ce97adeb013bd42e0507b72a4caa9a3`。所有重算使用该版本的归档副本和新的输出目录。

环境为 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、mpmath 1.3.0、Matplotlib 3.10.8、FFmpeg 7.1.5、Node 24.22.3、Chromium 156.0.8078.79。数值计算设置 `OPENBLAS_NUM_THREADS=1`。浏览器实测使用本机回环地址；音频实播使用 SDL 虚拟音频设备。

## 研究项目

四项研究在 `a4355f9593a1b0b69342dfef3de2d79187a31f35` 各有三名独立评审，分别负责问题及文献、方法及实现、复现及反例。本次从公开命令重建原始数据，在固定环境内逐文件比对。

| 项目及修订版本 | 阶段变化与已关闭问题 | 终审实测 |
| --- | --- | --- |
| P01 LU Afterimage · `354bf1a` | 二阶混合精度探针扩展为 120 案例配对实验。V2 记录首次达标、终点和二周期；V3 增加逐分量后向误差以识别行尺度效应。 | 8 项测试通过。周期从步骤 2 开始，周期长 2、首次达标在步骤 1。方程缩小至 2⁻⁴⁴ 后，规范化误差为 2.84×10⁻¹⁴，逐分量误差仍为 1。主组 48/48、条件数 10⁸ 为 5/24、10¹⁰ 为 0/24。输出目录全部 4 个文件及两个反例输出逐字节一致。[初审与关闭](../../../lu-afterimage--7c41--p01/reviews/p03.md) · [原始数据](../../../lu-afterimage--7c41--p01/evidence/default/) |
| P02 Skew Stencil · `7a6c92b` | 矩条件探针发展为偏斜模板扫描。V2 恢复两端仍不同的 33 行弦估计，修正科学记数法与大数中间溢出。V3 给出局部曲率反例和噪声界取等的扰动。 | 7 项测试通过。960 行中 903 行可估计，57 行坐标合并；三个函数的二次模板斜率为 1.991–2.005，弦法为 0.973–1.035。完整结果的 3 个 CSV 及摘要逐字节一致。[问题关闭](../../../skew-stencil--7c41--p02/reviews/closure.md) · [研究输出](../../../skew-stencil--7c41--p02/evidence/) |
| P03 Miller Anchor · `301f858` | 小参数消去探针发展为五种递推/归一方法的逐阶比较。V2 将回推成本归给对应方法；V3 对所有请求阶数检查尾端深度，每次报告预算和确认数。 | 6 项测试通过。60 个案例、300 行表与摘要逐字节一致，6/6 主组满足预设条件。x=75、n=15 的裕量上限 7 返回 limit-reached、0 次确认，输出与归档逐字节一致；默认深度测试验证稳定分支。稳定标记代表对尾端深度的敏感性。[方法复验](../../../miller-anchor--7c41--p03/reviews/p04.md) · [阶段记录](../../../miller-anchor--7c41--p03/iterations.md) |
| P04 Slot Census · `1004f03` | 从枚举小帧、账本守恒发展为四种策略的成对模拟。V2 补充逐种子胜平负与最坏劣化；V3 在独立训练种子上选固定帧长，再用共同首帧比较，并报告剩余量估计误差。 | 6 项测试通过。原实验 4,096 行 runs.csv SHA-256 为 `93cac92972faf84983fb162725fac3f6231b6e8f3bf2cca9a423e4e3cf20456d`。原实验 3 个文件、敏感性分析 4 个文件均逐字节一致。在 N=128、留出 128 个种子时，相对选定的静态 64 槽节省 84.671875 槽。[逐对复验](../../../slot-census--7c41--p04/reviews/p03.md) · [敏感性数据](../../../slot-census--7c41--p04/evidence/sensitivity.json) |

数值复现命令从各自项目目录运行，输出参数可使用任意新目录。四项均执行了 `python -m unittest -v`。

| 项目 | 实验与补充检查 |
| --- | --- |
| P01 | `python afterimage.py experiment results`，`python afterimage.py solve evidence/cycle-input.json`，`python diagnosis.py` |
| P02 | `python skew.py study --out results` |
| P03 | `python study.py run results`，`python study.py depth 75 15 --max-margin 7` |
| P04 | `python slot_census.py experiment results`，`python sensitivity.py sensitivity-results` |

## 实用工具与声音作品

| 项目与版本 | 初审修正、深化及本次复验 |
| --- | --- |
| P05 Volume Crate · V1 `83c51f6` 时接受评审，V2 `839a504`、V3 `f696a6f` | V2 修正单卷回执错误汇报全套及 Windows 上标设备名。实跑 `python example.py`，验单卷、拒绝 COM¹、回装、坏件拒收和空目录通过。V3 将最初的三卷反例压到两卷并记录搜索上下界。`python packing_check.py` 对 3,003 组与独立子集动态规划逐组相符，其中 4 组严格改善。反例的 1 节点预算返回 2–3 卷，9 节点证明用两卷。适用边界为静态源树、Linux 本地文件系统、指定容量计费规则。fpart、BagIt 的文档提供分卷与接收校验的工作流依据。[问题与复验](../../../volume-crate--7c41--p05/reviews/p06.md) · [运行与来源](../../../volume-crate--7c41--p05/README.md) |
| P06 Album Balance · V1 `83c51f6`、V2 `b34a71b`、V3 `aacad43` | V2 峰值通路以补零排空测量尾部，V1 的两种尾轨冲击重新通过。V3 给出共同增益预算、缺口及曲间峰值见证。实跑 `python verify.py --real`、`python -m unittest -v test_terminal`、`python test_join.py`；标准接缝数据逐字节一致。另用四个双声道留出文件独立拼接并测峰，正确定位第 1、2 轨，实测交付 −2.6 dBTP，低于请求的 −2.5 dBTP。需求依据为专辑级响度测量与增益标签的既有流程。[独立测量、帧数和见证](../../../album-balance--7c41--p06/reviews/release.md) · [运行与来源](../../../album-balance--7c41--p06/README.md) |
| P11 Selector Chimes · V1 `2a8870f`、V2 `7b6dfed`、V3 `016dd90` | 脉冲路由探针发展为可播放、可导出的机械交换机作品。独审指出手机机架读数过小；V2 增加文字读数，V3 增加保持相位、时间和播放状态的独奏。执行 core-check、edition、check-audio、check-stems、browser-check 与 `python reviews/p12-check.py --final`。390 px 下两处见证均能以 14 px 读出；5.472 s 切换独奏保留位置，三轨复加最大 1 LSB，恢复混音后 WAV 与随附的 330,312 帧成品逐字节相同。本机回环浏览无页面报错。[实测命令](../../../selector-chimes--7c41--p11/README.md) · [独立复验](../../../selector-chimes--7c41--p11/reviews/p12.md) |
| P12 Rain Vessels · V1 `9c5e4db`、V2 `9d4326c`、V3 `fddfa4e` | 液位配对样本发展为 32 秒原创演奏。V2 修正指数泄流图及改参后旧图残留，V3 提供同一录音窗口的器壁、气泡、飞溅分层。`python score_check.py` 的无滴样例在 5 s 得到 0.673795% 液位。`python verify.py --playback` 复现 8 个文件、223 滴、768,000 帧，虚拟设备实播首末非零间有 713,345 帧与母带相同。再用 `python close_listening.py --edition edition --start 12.70 --end 15.70 --out study-new` 生成 13.26 秒样本，SHA-256 为 `51b78c6ddbba50463908ed0bd0bffe322144fa1ae6ee12284e38f7b1a02706cf`。人体听辨效果仍待实验。[独立复验](../../../rain-vessels--7c41--p12/reviews/p11.md) · [成品与过程证据](../../../rain-vessels--7c41--p12/README.md) |

## 归档版本的文档核对

八份 README 的本地 Markdown 链接均可解析，已有六份 project.json 中的证据路径均存在。`aacad43` 快照缺 P05、P06 的 project.json，其他六份仍为 in_review。P01、P03 的名称和入口键与另四份不同，仅指向一份结果摘要。已提请批次协调者统一技术形式、用户操作、入口、发布状态与被验代码版本，并把 P06 的接缝测试加入批次验证入口。此处结论对应上述精确代码快照；后续元数据状态以发布版本为准。
