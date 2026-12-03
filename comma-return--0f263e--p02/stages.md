# 开发与复验记录

## V0 / V1

V0 以精确有理数检查完全保持纯律的回归差，见 [原始输出](evidence/v0.txt)。V1 固定九条实际输入、阈值与主检验，冻结提交 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e` 由三位独立评审批次复验。126 个图求解结果与逐音独立线性规划一致。主假设被拒绝。[方法审查](reviews/method-v1.md) · [复现审查](reviews/reproduction-v1.md) · [背景审查](reviews/context-v1.md)

## V2 · 曲首与定锚

三份独立意见均发现改变曲首会改变强制零偏移的根音。V2 允许任意事件作为零偏移定锚；对九段在八音分预算下的全部 96 种不同循环切点，分别计算新首根定锚和保留原事件定锚的两种结果。后者是检查边界顺序是否引入伪差的对照。固定和自适应律都接受相同干预。用独立出现音符变量的线性规划复核 384 个结果。见[逐切点数据](evidence/origins/cuts.csv)、[数值复验](evidence/origins/verification.json)和[阶段 SHA-256](evidence/v2.sha256)。

AC-3 从 C 起原改善 34.36%，把 Am 移到曲首并将其定锚，两种误差均为 7.641287¢。把曲首移到同一个 Am 但仍将原 C 的根音偏移固定为零，所有切点的两模式最优值与移位前最多差 5.69×10⁻¹⁴¢。这个补充实验在审查后设计，所有切点共享同一谱面，不能作为新增主样本。每条负环与逐音上界仅证明该段、该预算、该定锚与该组严格连音条件下的最优值。

重现命令为 `python -B compass.py origins --out /tmp/comma-return-origins` 和 `python -B verify_origins.py`。原 V1 四份归档仍通过逐字节重放。

## V3 · 听同一段乐谱的两个可核查实例

Stange 等人的工具让演奏者听调律效果，V1 只输出音分，纸面最优与物理声波之间缺少可核对环节。V3 新增标准库 PCM 渲染；以 BC-3 固定起点、8¢ 预算的两套最优解生成同演奏条件的 8 秒文件，以及两个逐音采样时段表。每份包含 176400 帧、24 个独立起音，相邻共同音连续维持。用频谱插值逐和弦读取 WAV 中的 48 个基频，最大偏差分别为 0.00077¢ 与 0.00107¢。复核声部持续、采样数、无削波、由音高重算的和弦误差，以及重新导出五个文件逐字节相同。详见[验证](evidence/listening/verification.json)、[渲染设置](evidence/listening/render.json)和[阶段 SHA-256](evidence/v3.sha256)。

重现命令为 `python -B compass.py render examples/bc-three.json --budget 8 --out /tmp/comma-return-audio` 和 `python -B verify_listening.py`。同一环境复验可重现哈希；不同系统数学库、解释器版本可能导致 PCM 最低有效位不同。音色是固定六谐波的合成音，音区与时值固定。这里交付可试听实例和频谱测量，没有对听者的偏好或识别阈值进行测量。
