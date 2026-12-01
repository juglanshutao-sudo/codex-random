# 阶段记录

## V0 · 独立校验

风险是把二遍归一化后的指标误当原输入，或把无穷值写成正常读数。预设检验为 48 kHz、4 秒、997 Hz 的两个单音与一段数字零，与 libebur128 偏差 ≤0.15 LU，静音无有限积分响度。执行 `python3 reference_check.py`。FFmpeg 读到 −23.05、−43.05 LUFS，独立库读到 −23.01054、−43.01034 LUFS，静音均无可用积分响度。数据与 FFmpeg 的完整输出字段在 [v0-crosscheck.json](evidence/v0-crosscheck.json)。

## V1 · 可交接的端到端程序

实现 CSV 节目约定与命名配置、实际音频流映射、解码、单声道播放解释、按项判定、逐轨账表及异常表。FFmpeg astats 的样本峰值用于消除数字零与极弱音的歧义。写入以新输出目录一次落盘，旧表保留。随仓库交付自制双轨有声节目与三个故障夹具。

实际运行 `python3 ledger.py examples/delivery.csv examples/profiles.json evidence/v1-handoff` 得到 7 项、2 通过、5 项需复核。主节目 −23.01 LUFS，单声道双路同播模式高 3.02 LU；短峰样例同时验证“响度合格、峰值超标”。运行 `python3 -B test_ledger.py` 检查正常流程、缺件、坏文件、错语言、无效配置、非法日期、静音及旧输出保护。验收数据见 [ledger.json](evidence/v1-handoff/ledger.json)。

等待非作者评审。深化方向是把瞬时问题定位到具体时段，并绑定源媒体身份，方便交付人员在混音工程中复核。
