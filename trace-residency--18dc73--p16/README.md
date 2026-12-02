# 四态占时簿 · Trace Residency

数字仿真中，两个驱动器争用同一根线会产生 X，读不到波形的时间也可能被查看器画成一片 X。这个命令行工具逐位核对 VCD 在指定时间窗内的 0、1、X、Z 和未观测时长，定位每段状态对应的原始行。可通过层级别名查找同一信号。

## 在样本上运行

在此目录使用 Python 3.9 或以上版本。主程序与测试均只用标准库，输出为 UTF-8 兼容 CSV，错误写入 stderr，退出码为 2。

```sh
python3 residency.py samples/turnaround.vcd --signal top.link
python3 residency.py samples/turnaround.vcd --signal top.monitor.data --view spans
python3 residency.py samples/boundaries.vcd --start 3 --end 10 --signal chip.flag --view activity
python3 -m unittest discover -s tests -v
```

Icarus Verilog 仿真了两端驱动的四位三态总线。在 18 ns 内，最低位分到 0、1、X、Z 和 U 的时间依次是 **2、6、3、4、3 ns**。X 在 [5,8) 出现，对应两端同时输出不同数据。U 在 [10,13) 出现，对应暂停写波形。可从 `top.monitor.data` 追溯这两段的原始 VCD 第 39、47 行。[总线统计](evidence/turnaround-summary.csv) · [按段追查](evidence/turnaround-spans.csv) · [原始波形](samples/turnaround.vcd) · [驱动电路](samples/turnaround.v)

## 读报告

- `--signal` 接受全路径的大小写敏感 shell 通配符，例如 `--signal 'top.monitor.*'`。可以重复，从任一别名进入。对向量使用声明名 `top.link`，输出按声明方向逐位展开。第一条声明作为显示名，`aliases` 是 JSON 字符串数组。同一个 VCD 标识码只计一次。
- `--start`、`--end` 分别指定包含的起点与排除的终点。无单位整数表示原始时刻。加单位的整数或十进制小数表示物理时间，端点须对齐该文件的时钟刻度。默认窗口是 [0, 最后一个源时标)，越界或空窗报错。窗口左边沿继承先前状态，右边沿的写入对本窗贡献为零。未初始化的位从起点记作 U。
- `summary` 列出各态的刻数和物理时长。物理单位默认取自 `$timescale`，例如 7 刻 × 10 ps = 70 ps。百分比分母为整个窗口，以两位小数显示；五项原始时长之和精确等于窗口。
- `spans` 的区间也是左闭右开。每行对应一个位的持续状态及来源，`source_tick` 可以在窗口之前。未初始化状态的来源留空。U 是本工具的无观测标签。进入 `$dumpoff` 后立即将各位标为 U，忽略暂停时的值，重新 `$dumpon` 后仅当看到该标识码新值才恢复。
- `activity` 按标识码、时刻和源文件顺序列出每笔记录。相同时标重复出现仍属同一组，最终有效写入决定这一刻之后的驻留。记录含源行、序号、展开值和整组前后状态。`dumpoff` 行表示暂停对当前信号的影响，`ignored_off` 行保留被忽略的原始值。它能揭示 VCD 实际记录的写入，生产者若在落盘前合并毛刺，VCD 无法重建这些变化。[同刻三笔写入示例](evidence/boundaries-activity.csv)

## 输入边界

支持 ASCII 文本 VCD，需有唯一的 1、10 或 100 倍 s / ms / us / ns / ps / fs 时间尺度、闭合层级及 `$enddefinitions`。接受 0/1/X/Z 大小写标量、二进制向量、连写或独立的 `[left:right]` 或 `[bit]` 声明后缀、暂停与恢复快照。缩写向量以 0 左扩展，若最左位为 X 或 Z 则以相同状态扩展。不同方向的别名按位在值字符串中的位置对应。可混入 real、realtime、shortreal、real_parameter、event、string 声明，这些量跳过。VHDL 九态、EVCD、FST、十进制向量及强度值超出支持范围。冲突声明会报告重叠位的完整路径及两处声明行号。互不重叠的切片可以共用信号名。缺少时标和越界值也会报错。

解析会顺读整个文件做语法与时标检查，在内存中保存匹配信号的记录及输出区段。大文件宜缩窄信号选择，窗口缩短不会减少读取的输入字节数。选择信号不支持单独选取向量内部的一个位。

## 样本与复验

`samples/turnaround.vcd` 是随附 HDL 的 Icarus Verilog 12.0 实际输出。已安装 `iverilog` 和 `vvp` 时，可运行下面第一条命令在临时目录重建，并逐行比较所得统计。波形日期随重建时间变化。第二条命令在已有样本上运行，无需模拟器。

```sh
sh tools/regenerate.sh
python3 residency.py samples/boundaries.vcd --start 3 --end 10
```

手工边界夹具刻意保留了通常被模拟器折叠的同刻三写、正反两个向量别名和恢复后遗漏的信号。自动测试对模拟波形全部 171 个非空整数窗逐位核对 HDL 驱动时序，并对手工样本检查窗前延续、10 ps 计量和错误退出。[边界报告](evidence/boundaries-summary.csv) · [测试记录](evidence/test-run.txt) · [错误实例](evidence/error-window.txt)

[需求与参照](docs/research.md) · [阶段记录](docs/stages.md) · [独立词法探查](evidence/risk-probe.txt)


## 用物理窗口对照两种模拟器

VHDL 的两个并发赋值驱动同一根 `std_logic_vector` 总线。GHDL 输出的 VCD 以 1 fs 为一刻，Icarus 的 Verilog 波形以 1 ns 为一刻。在 [0,10 ns) 内两份电路都先悬空，2 ns 时第一个驱动器接入，5 ns 时第二个接入产生争用，8 ns 时第一个退出。10 ns 时 Verilog 关闭转储，双模拟器比较截止于此时。GHDL 的比较范围是导出后 VCD 表示的四态。[VHDL 源码](samples/turnaround.vhd) · [GHDL 原始输出](samples/turnaround-ghdl.vcd)

```sh
python3 -B residency.py samples/turnaround.vcd --signal top.link --start 1ns --end 10ns --unit ns
python3 -B residency.py samples/turnaround-ghdl.vcd --signal turnaround.link --start 1ns --end 10ns --unit ns
python3 -B tools/compare_simulators.py
sh tools/regenerate-pair.sh
```

前三条命令仅需 Python。最后一条用 PATH 中的 `iverilog`、`vvp`、`ghdl` 在临时目录重建两份原始波形并核对。对同一个 [1,10 ns) 窗口，两份结果的最低位均为 2 ns 低、3 ns 高、3 ns 争用、1 ns 悬空，U 为零。两种源格式分别使用 [1,10) 刻和 [1000000,10000000) 刻；源定位、时标与事件序号保留原生坐标。[Icarus 报告](evidence/icarus-v3.csv) · [GHDL 报告](evidence/ghdl-v3.csv)

`--unit` 控制 summary 和 spans 的物理时长列，接受 s、ms、us、ns、ps、fs。十进制换算使用整数精确运算，非对齐端点会返回 2。例如 GHDL 的 [0.000001ns, 2fs) 时长精确为 0.000001 ns；1ns/刻的 Icarus 波形无法定位这个端点。未给 `--unit` 时仍沿用原始物理单位。测试按 HDL 驱动表核对两份波形共 55 个非空整纳秒窗口、220 个位窗口及 1100 项物理时长。大文件记录保留的内存开销与 V1 相同。[模拟器实测](evidence/simulator-pair-v3.txt) · [九项回归](evidence/test-v3.txt)

## 交付与复验

[初评](docs/review.md) · [修正后的独立复验](docs/retest.md)
