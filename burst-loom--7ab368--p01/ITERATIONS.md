# 双突发交织台的实验记录

## V0 · 可行性

问题是相同失包个数能否产生可重复的相位差异。先写独立的计数探针，6 个轮转组、每组 4 个源包，两段长度均为 2。执行 `python3 feasibility.py` 得到 [逐间距的起点数、最小与最大残留](evidence/v0.csv)（无表头，列依次为 d、起点数、最小值、最大值）。d=4、6、7 的所有起点分别余 0、4、2。V0 的计数使用模 6 直接分组，尚未重建数据字节，故 V1 的检验引入独立解码路径。

## V1 · 从原始字节到失败见证

实现三个同码率布局，共用编码、掩码与真实观察输入的 XOR 解码。两个 JSON 示例含已知 0 值、数据段和校验擦除。执行 `python3 loom.py replay examples/resonance.json`、`python3 loom.py study evidence` 及 `python3 verify.py`。主扫描 17,991 次解码；三种布局在同重量随机模型上各有 3,840/10,626 个全修子集。独立 GF(2) 行空间解算器验证全部小码掩码，闭式区间公式在 1,701,252 个条件实例上与物理掩码计数一致。见 [原始数据](evidence/primary-raw.csv)、[完整参数扫描](evidence/sweep.csv)、[实验图](evidence/gap-profile.svg) 和 [可重放见证](evidence/replay.json)。每包仅用一个字节，没有跨帧发送和实网延迟模型。后续独立检查可用不同几何、任意显式掩码和实验对象重算。
