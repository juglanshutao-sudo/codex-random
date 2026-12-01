# 毛刺时序台 · Hazard Relay

给数字逻辑学生的门级时序实验台。同一个选择器可以在两种门延迟模型下产生不同波形。样例在 10 ns 翻转选择信号，两个逻辑上始终应为 1 的输出中，传输门在 14–16 ns 跌为 0，惯性门保持为 1。将反相器延迟从 2 改成 4 ns，两条输出都会跌为 0。

![样例运行得到的五条波形。14 到 16 ns 的黄色带内，传输输出为零，惯性输出为一。](evidence/waveform.png)

## 运行实验

在本项目目录运行。仿真、校验和 VCD 导出只使用 Python 3.10+ 标准库，实测 Python 3.12.14。无需下载样例或配置工作目录以外的文件。

```sh
python3 hazard.py examples/reconvergent.json --vcd demo.vcd
python3 hazard.py examples/reconvergent.json --delay inv=4 --watch out_t --watch out_i
python3 hazard.py examples/reconvergent.json --model inertial --watch out_t
```

终端表只列出发生变化的值。用 GTKWave 打开文件，展开 `circuit` 并添加 `sel fast slow out_t out_i`。两路输出各自使用同为 3 ns 的 OR 门。橙色波形的低电平来自 `fast` 在 11 ns 下降，`slow` 在 13 ns 才上升。传输门把这两个边沿分别平移 3 ns。惯性门在 13 ns 取消了原定 14 ns 下降的边沿。把 `inv` 改为 4 ns 后，两路输出都在 14–18 ns 为低。[样例网表](examples/reconvergent.json) · [原始波形](evidence/reconvergent.vcd) · [调参输出](evidence/retimed.txt)

## 在波形上量脉宽

下面两条命令直接重开已导出的 VCD。第一条能够独立复核 14–16 ns 的毛刺，第二条生成可分享的图。

```sh
python3 waveform.py evidence/reconvergent.vcd --signals out_t out_i --between 14 16
python3 evidence/plot.py evidence/reconvergent.vcd -o timing.png --signals sel fast slow out_t out_i --compare out_t out_i
```

游标处的值包含该刻刚发生的边沿。占空时间取左闭右开区间 `[开始,结束)`，游标间的边沿计数取 `(开始,结束]`。在这个 2 ns 窗口内，out_t 的低电平占满 2 ns，到右游标已恢复为 1；out_i 的高电平占满 2 ns。JSON 的 `closed_pulses` 始终列出整份文件中两端均有实际可见边沿的电平段，首尾开放段不计入。没有闭合脉冲的线也可量游标间的高低电平。波形读取器接受本工具生成的 1 ns、二值、单层标量 VCD。[游标结果](evidence/cursors.json) · [4 ns 调参测量](evidence/retimed-cursors.json)

绘图读取文件最后时刻，可用 `--signals` 改选和排序信号，省略时绘制全部。指定 `--compare A B` 后，仅给两线观测值不同的时间区间着色。调长反相器后，两条输出仍然同时有毛刺，此时图中没有差异色带。[调参图](evidence/retimed.png)

## 网表与时间规则

JSON 顶层包含三个字段。示例包含了完整的最小电路。

```json
{
  "inputs": {"a": 0},
  "gates": [{"op": "BUF", "in": ["a"], "out": "y", "delay": 3, "mode": "transport"}],
  "stimulus": [{"at": 10, "set": {"a": 1}}, {"at": 12, "set": {"a": 0}}]
}
```

- 时间和门延迟均为非负整数纳秒。每个信号只有一个驱动，名字使用 ASCII 字母、数字和下划线，首位须为字母或下划线。位值为整数 0 或 1。
- BUF、NOT 接受一个输入。AND、NAND、OR、NOR、XOR、XNOR 接受至少两个输入，XOR 计算所有输入的奇偶性。门可以前向引用。检测到反馈时报告环路径。
- 输入初值代表 0 ns 之前已稳定的电路状态。0 ns 的激励与其他时刻一样处理，导出 0 ns 时间批次结束后的可观察状态。
- 同一纳秒先提交全部到期输出和外部变化，再按拓扑顺序传播零延迟门、求值受影响的下游门。相同时间对同一输入的相同写入可合并，冲突写入报错。瞬时组合路径只暴露该时刻的稳定结果。
- 默认模式为 `inertial`。在逻辑目标改变时撤销未到期的旧边沿。如果输入变化而逻辑目标未变，原截止时间保持。正好持续门延迟长度的脉冲能够通过。`transport` 保留每次逻辑目标改变，将它们等时平移。
- `--delay WIRE=NS` 可重复指定。 `--model` 统一覆盖门模式。 `--watch WIRE` 可重复指定，对终端和 VCD 同时生效。未指定时输出所有线。VCD 额外保留 1 ns 末尾观测区间。

## 验证与复现

```sh
python3 probe.py
python3 -m unittest -v
python3 hazard.py examples/reconvergent.json --vcd evidence/reconvergent.vcd
python3 verify_vcd.py
python3 stress.py
python3 verify_ghdl.py
```

`verify_vcd.py` 需要 GTKWave 随附的 `vcd2fst` 与 `fst2vcd` 可在 PATH 找到，已用 Debian GTKWave 3.3.121-1 实跑。原文件经两次格式转换后，全部 8 条线的名字、取值与时间一致。图像由样例 VCD 导出，绘图的可选依赖为 Matplotlib 3.10.8。压力样例有 2,159 个重汇合门、32 个同时输入批次，36,287 条边沿与逐级逻辑判据一致。最后一条需要 GHDL，在 5.0.1 上实测独立 VHDL 描述，改变反相器延迟的 5 次运行均逐边沿匹配。[规模实测](evidence/stress.json) · [GHDL 对照](evidence/ghdl.txt) [15 项测试](evidence/v3-tests.txt) · [GTKWave 往返](evidence/gtkwave.txt) · [迭代与参照](NOTES.md)

工具处理有限、无反馈、单驱动的二值组合网络。单个门的上升与下降延迟相同，支持混合两种模型。模拟时间跳至下一事件，存储量随事件和可见变化增加。没有模拟电压、亚稳态、触发器或真实芯片的工艺变化。对特定电路测得的脉宽需要另外取得器件数据和示波器测量。

负责人为批次 20261202-a9f31e 的 P14。网表、代码、图与实验激励均为本项目原创，按 MIT 许可再发布。[许可](LICENSE)

[独立评审、修正情况与最终复验](docs/review.md)
