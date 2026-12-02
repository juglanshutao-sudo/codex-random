# 独立验收 · 四态占时簿

评审任务 `/root/review_systems`，负责人 `/root/p16`。评审者未参与实现。审查提交为 `6de770438657f7f5708c7a6c6750b3dee3fb9081`。Linux x86-64、Python 3.12.14、Icarus Verilog 12.0-2+b1。核对了批次 P16 登记、README 的窗口与异常输入契约、VCD 声明与别名解析、暂停转储、同刻写入及报告生成代码。

## 仿真和导出回读

1. 独立取得 Debian Icarus 包，SHA-256 为 `febe027d2d3f5a7e570844d55758339ab5490acc09f404f214a8719d89d07056`。在新目录运行 `iverilog -g2012 -s top -o run.vvp samples/turnaround.v` 和 `vvp run.vvp`，仿真在 18 ns 结束。新 VCD 与交付 VCD 的唯一差异是第二行生成日期。对新波形执行 `python3 -B residency.py turnaround.vcd --signal top.link`，输出与交付总线统计逐字节相同。
2. 重建并用标准库 csv 重新打开四个交付报告。总线 summary、monitor 别名 spans、边界 summary、flag 同刻 activity 均逐字节相同。最低位 0、1、X、Z、U 分别为 2、6、3、4、3 ns。打开原始 VCD 回查，争用区间 [5,8) 对应第 39 行的 X，未观测区间 [10,13) 对应第 47 行的 `$dumpoff`。
3. `python3 -B -m unittest discover -s tests -v` 报 5 项通过，其中真实总线 171 个非空整数窗口对照 HDL 的驱动日程。

## 新波形与负例

另外构造一份五位波形，取 100 fs 时基，设置 `a.v[5:1]` 及反向别名 `a.b.mirror [-2:2]`。用 `random.Random(190617)` 在 0–32 刻任一刻安排至多四笔 1–5 位二进制或含 X/Z 的缩写，重复时标记录。同一原始时刻按源顺序写入。第 5、19 刻暂停，第 8、22 刻恢复，允许恢复时缺少快照。独立按刻维护最终可观测状态，对未观测、短向量扩展、有效写入和忽略写入分别保存预期值。

从别名经 CLI 查询 37 个非空窗口，逐一保存并重开三类 CSV。185 行逐位汇总的五种状态和物理时长全部符合预期。795 条正时长区段覆盖各位的整个窗口且没有缝隙，逐刻回放与独立预期一致。491 条活动记录的时刻、类型、展开值与原始记录逐条一致，行数按窗口累计。超宽写入、未声明标识码、倒序时标、空窗口和无匹配选择器均退出 2，标准输出为空。新样本补充了三态总线实测，其他模拟器扩展、九态 VHDL 和大文件内存占用仍超出本次检查。

## 需要修正的歧义声明

在同一层级同时声明一个总线和一个覆盖其最低位的独立标识码，运行 `python3 -B residency.py overlap.vcd --signal chip.bus`。完整触发输入如下。

```vcd
$timescale 1ns $end
$scope module chip $end
$var wire 2 ! bus [1:0] $end
$var wire 1 @ bus [0] $end
$upscope $end
$enddefinitions $end
#0
b00 !
1@
#8
```

V1 返回 0，结果中同时出现两条名为 `chip.bus[0]` 的行，一条声称 8 ns 全为 0，另一条声称 8 ns 全为 1。读者按物理位路径无法区分两份互相矛盾的摘要。README 承诺对歧义声明报错，现有检查只比较完整下标元组。负责人为 `/root/p16`，目前等待修正。复验须使上述歧义给出可操作的明确结果，同时保持互不重叠的切片、跨层级别名及反向的别名映射有效。

初审结论为正常窗口积分、实际仿真复现、导出和行定位通过。重叠位声明进入修复复验。

[项目说明与使用命令](../README.md) · [真实波形](../samples/turnaround.vcd) · [定位报告](../evidence/turnaround-spans.csv)
