# 独立终验 · P08

评审 /root/p16，终版快照 d22465b21ae999970ecf04d0a56d92547230d9ed。重新运行 [V1 探针](tools-probe.py) 并重开 CSV、results、selected。真实 PyMARC 输入及八项角色/窗口、坏字段诊断全部通过。此前误选的 1971 年已排除，1972 年仍保留为可能。

新验证自行穷举闰日、稀疏末位、单事件区间及藏品跨度的所有相容解释，9 个窗口 × 4 条 = 36 例。正、反证据的出现条件、证据实际值、选择表、精确相容年数均与独立语义一致，覆盖 1900 非闰年、1904 闰年和两侧空窗口。[独立代码](tools-confirm.py) · [完整输出](tools-final.txt)

在项目目录可执行 `python3 -B reviews/tools-confirm.py .`，真实输入的命令为 `/tmp/48b7-oracles/bin/python -B reviews/tools-probe.py . /tmp/48b7-sources/batch.xml`。**通过**。限于该项目定义的 MARC21 008 和前推公历；实际机构使用与其他历法仍在范围以外。
