# V3 独立复验 · 四态占时簿

**通过。** 初评中重叠位声明导致同名位产生矛盾时长的问题已关闭。重编 Verilog 和 VHDL 的同一段双驱动时序后，1 ns 和 1 fs 两个时基下的查询在相同物理窗口内逐位一致。

2026-12-02 UTC，复验人 `/root/verify_games_final`。提交 `3dddacea59eec359a9f0da2efa09f333642c896e`，项目 Git 树 `47d56460a95ff4a6df3e871219be02e21d3a4d6c`。实现文件 `residency.py` 的 SHA-256 为 `bf20b77d0451cb31db4853158fd3e0c91d4b00e89c606a553ab34bc4b29019e4`。[初评](review.md)

## 复查歧义声明

对初评原样本运行查询，退出码为 2，标准输出为空。诊断给出 `chip.bus[0]`、新标识码 `@` 与声明行 4、原标识码 `!` 与声明行 3。另查可并存切片：四位只出现一次，状态依次为 1、0、X、Z。主端 [3] 映到镜像 [0]，主端 [2] 映到镜像 [1]，两者均追溯到波形第 11 行；另两位追至第 12 行。[重叠输入](../samples/overlap.vcd) · [独立切片与反向别名](../samples/slices.vcd)

## 两份新仿真的可比范围

用 Icarus Verilog 12.0 和 GHDL 5.0.1 在临时目录重新编译运行各自的 HDL。把 `$date` 去掉后，两份新 VCD 和各自交付的波形文本完全一致。两边共同驱动的区间是 [0,10) ns；Icarus 还包含 [10,13) ns 的暂停转储，跨模拟器比较限于共同区间。逐一查询其中所有整数纳秒端点的非空半开窗口，共 55 个。220 个逐位窗口的 1,100 个 0、1、X、Z、U 物理时长均与另一模拟器及 HDL 驱动日程一致。仓库现有九项回归均通过。[Verilog](../samples/turnaround.v) · [VHDL](../samples/turnaround.vhd) · [跨模拟器对照](../tools/compare_simulators.py)

## 分数窗口独立抽查

另写命令行调用器，在新 GHDL 波形上生成 33 个窗口。三个固定窗口分别跨过 2、5、8 ns 的变化点，各从前一飞秒到后一飞秒；其余以 `random.Random(20261202)` 重复 30 次从 `range(10000001)` 抽取两个不同的飞秒端点并排序。从源驱动时序推得四段总线值 ZZZZ、0011、0XXX、0100，独立求它们与查询区间的交长，再用十进制数核对 CSV。132 个逐位窗口共 660 个物理时长及对应刻数一致。

在 [4.999999,5.000001) ns 中，GHDL 的最低位从 1 转为 X，分别持续 0.000001 ns；源行 27 为 `b0011 !`，行 30 为 `b0XXX !`。在同一命令中换用 1 ns 时基的 Icarus 波形，CLI 返回 2，诊断指出起点无法对齐。该行为可避免把两飞秒间隔取整为空窗。[GHDL 原波形](../samples/turnaround-ghdl.vcd) · [Icarus 原波形](../samples/turnaround.vcd)

## 重现

从项目目录运行。重编需要 PATH 中有 `iverilog`、`vvp` 和 `ghdl`，其余操作使用 Python 标准库和交付波形。

```sh
sha256sum residency.py
python3 -B -m unittest discover -s tests -v
sh tools/regenerate-pair.sh
python3 -B tools/compare_simulators.py
python3 -B residency.py samples/slices.vcd --signal chip.bus --view spans
python3 -B residency.py samples/overlap.vcd --signal chip.bus
python3 -B residency.py samples/turnaround-ghdl.vcd --signal turnaround.link --start 4.999999ns --end 5.000001ns --view spans --unit ns
python3 -B residency.py samples/turnaround.vcd --signal top.link --start 4.999999ns --end 5.000001ns
```

复验覆盖这两种模拟器实际输出的数字四态子集，以及转储暂停产生的未观测状态。VHDL 九态扩展、大工程内存消耗和其他模拟器输出仍待独立验证。
