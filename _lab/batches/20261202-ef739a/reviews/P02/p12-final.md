# P02 独立终审 · 整条门槛曲线与逐人风险

评审人 p12。复制隔离后的交付源码运行，以下文件与提交 `3a836ac358e8c9b9943718df2a7fa77f0ef6fb30` 对应路径逐字节相同。在同一 Linux 主机 CPython 3.12.14 上复测。

八项测试通过。重新执行 `python -B validate_profile.py`、README 中 20 人 sweep、五人门槛 7 的 compare、`python -B pivotal.py study --out /tmp/p12f-voting`。20 人曲线、9,216 行模拟记录及 18 行汇总分别用 cmp 与交付文件比较，逐字节一致。每个不同权重的 524,288 个带标签前置子集直接核准门槛 31。其风险比为 1882313487100706/1134463939530433，约 1.65921。62 种门槛中 6 个配对增险、56 个降险。

P09 的逐人问题用五人例复验，总比为 346/245 的同时两个小权重者的协方差各为 −1/144。P12 的整条曲线要求由 sweep 完成。P13 所关心的对偶、零风险和平局用四人任意权重 0..2、每一个门槛的独立全排列实测；直接调用新 QuotaProfile 而非旧子集算法，324 组的边缘概率和同人双关键票概率全部相等。9,1 的 2..9 门槛另由 CLI 确认输出 zero-risk 且比值留空。有限模型下通过，估计风险按关键票评估次数计量。[独立全排列](p12-final-check.py)

## 复验源码和原始证据的 SHA-256

```text
7f4baf5f30481abdec59370a6d6e0f620ed31e7d1e5bc0217c89253bcdb74377  pivotal.py
d570747dac6431ddd2030cbe630238a49298e6954ff2b6e98eb390602516e9ca  power.py
184a052c479fbdbc30ecbf5065ef76f98334505a61b26da56a12b8b9f9acc3d8  validate_profile.py
107f055aab8bdb445e5cbdbd88ef5253ca60ac2562a01df65890b332f848e428  evidence/quota-paper.csv
14d59a76f224a4b83792d3337117c79e358ae1e329d4d8ef38b936219e791a0e  evidence/quota-mixed.csv
8f7f5296da9a042cab92f909e9aefae6458f7f72c55321df0abd68e173ef6547  evidence/runs.csv
```
