# 阶段记录

## V0 · 独立校验

风险是把二遍归一化后的指标误当原输入，或把无穷值写成正常读数。预设检验为 48 kHz、4 秒、997 Hz 的两个单音与一段数字零，与 libebur128 偏差 ≤0.15 LU，静音无有限积分响度。执行 `python3 reference_check.py`。FFmpeg 读到 −23.05、−43.05 LUFS，独立库读到 −23.01054、−43.01034 LUFS，静音均无可用积分响度。数据与 FFmpeg 的完整输出字段在 [v0-crosscheck.json](evidence/v0-crosscheck.json)。

## V1 · 可交接的端到端程序

实现 CSV 节目约定与命名配置、实际音频流映射、解码、单声道播放解释、按项判定、逐轨账表及异常表。FFmpeg astats 的样本峰值用于消除数字零与极弱音的歧义。写入以新输出目录一次落盘，旧表保留。随仓库交付自制双轨有声节目与三个故障夹具。

实际运行 `python3 ledger.py examples/delivery.csv examples/profiles.json evidence/v1-handoff` 得到 7 项、2 通过、5 项需复核。主节目 −23.01 LUFS，单声道双路同播模式高 3.02 LU；短峰样例同时验证“响度合格、峰值超标”。运行 `python3 -B test_ledger.py` 检查正常流程、缺件、坏文件、错语言、无效配置、非法日期、静音及旧输出保护。验收数据见 [ledger.json](evidence/v1-handoff/ledger.json)。

独立审查者实际复现 7 行交接、视频流优先且两条音轨倒序的容器、契约等号边界、坏配置；报告结论 PASS。审查范围与提交信息见 [review_workflows.md](reviews/review_workflows.md)。以下内容是作者的后续实现与验证记录。V1 数据保留在原目录。

## V2 · 原媒体换件追溯

首轮独立评审没有提出需修复的已承诺流程缺陷。实际交接比较暴露一个范围缺口：V1 保存清单和配置摘要，相同路径在交付后被新的文件覆盖时，旧表无法证明原媒体身份。新增每文件单次分块 SHA-256、重复音轨缓存、按交付路径与上一份账表对比、开关 `--previous`、批内源变动检测。即使响度满足要求，字节改变也需接件人确认。兼容 V1 表时记录缺少身份。

在同一文件名下先交节目台标，再交同一原件，随后用故障样片替换，结果依次为未比较、unchanged、SOURCE_REPLACED 与 TRUE_PEAK_HIGH。更换前后摘要分别以 b1249539、e22e40c7 开头。稳定批次结果仍是 7 项、2 通过、5 需复核。证据见 [V2 原表](evidence/v2-handoff/ledger.json) 与 [换件实验](evidence/trace-experiments.json)。

## V3 · 真峰值的可复听时段与声道

V1/V2 可以发现节目超峰，接件人仍须手动查找具体瞬态。新增 [局部重建扫描](peak_trace.py)、每节目复听窗口、逐声道标记、合并连续窗口与人可读 CSV。只在全节目真峰值超限后再次解码。实际测量对照表明，直接使用 ebur128 累计真峰值会在本例 2.2 秒产生误报。局部扫描在该窗测得 −19.999943 dB，并把实际 2.000–2.002 秒瞬态定位到 [2.000–2.100 秒](evidence/v3-handoff/peak-events.csv)。

额外生成 48 kHz 立体声交错样本，只有右路有 12 kHz 脉冲，信号在采样点之间达到峰值。全轨 sample peak −3.275 dBFS、loudnorm 真峰 −0.26 dBTP；三次局部估计均 −0.260265 dBTP，窗口正确覆盖已知时段，尾窗未被补到 1.1 秒。相邻窗口合并、无交叉的局部结果、换件旧版兼容和批内变动均有针对性回归。实测详见 [trace-experiments.json](evidence/trace-experiments.json)。运行 `python3 -B -m unittest discover -v`、`python3 -B verify_release.py`，后续独立复验由审查方记录。

当前定位精度为 100 毫秒。局部数值受 FFmpeg 重建方法影响，节目合规仍使用全轨测量；目前仅验证本机 FFmpeg、几种可重建素材和测试混音，真实交付方仪表对照仍待实际条件。
