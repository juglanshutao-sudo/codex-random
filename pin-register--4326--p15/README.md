# 节拍电路簿

给小型同步电路写一张网表，再逐拍观察时钟上升沿两侧的输入、寄存器与组合门。例子包含一只十进制计数器，以及一个能揭示错误更新顺序的三位移位环。运行需要 Python 3.10+，仿真和导出均只用标准库。下列命令从本目录执行。

```sh
python3 beat.py examples/ring.net examples/ring.json
python3 beat.py examples/decade.net examples/decade.json --vcd counter.vcd > counter.csv
python3 beat.py examples/cycle.net examples/ring.json
python3 -B -m unittest discover -s tests -v
```

移位环初态按 a、b、c 排列为 100；第一拍沿后为 010，第二拍为 001，第三拍回到 100。CSV 每拍两行，可在表格工具中依次查看 before 和 after。VCD 使用 1 ns 刻度，首帧在 0 ns 展开，然后 5 ns 上升、10 ns 下降。每个下降沿同时放入下一拍输入，最后一次下降仅把时钟拉回低电平。文件可直接交给 VCD 查看器。[网表](examples/ring.net) · [完整轨迹](evidence/ring.csv) · [可下载波形](evidence/ring.vcd)

## 从真值到网表

每行一条声明，井号后为注释。普通信号名以英文字母或下划线开头，后续可含数字。0、1 是常量；clk、tick、phase、time_ns 保留给波形及轨迹。可先引用后声明，一根信号只允许一处驱动。

|声明|行为|
|---|---|
|`input reset`|由时序 JSON 驱动一级输入|
|`reg q 0 d`|q 初值为 0，各上升沿采样同一沿前的 d|
|`gate m xor a b`|将 a、b 异或送到 m|
|`gate d mux s low high`|s 为 0 选择 low，为 1 选择 high|

组合门支持单输入 buf、not，双输入 and、or、xor 和三输入 mux。时序是非空 JSON 数组，每项为一拍，须给全该拍各输入且只接受整数 0、1。没有输入时一拍写作 {}。仿真先按组合依赖计算到稳定，存下所有 D，同时更新各 Q，再使用新 Q 重算组合门。纯组合电路也能运行。网表或输入非法时退出 2，诊断写到标准错误。观察不符合预期时退出 1，成功退出 0。组合环例子提供带源码行的有向闭环，下游 tail 不在环内。

## 真实课程案例

HDLBits 的 Count10 练习要求输出 0 至 9、以高有效同步复位归零。这里用四个单比特寄存器和进位逻辑独立实现该规格。[题目原文](https://hdlbits.01xz.net/wiki/Count10) · [计数器网表](examples/decade.net) · [输入](examples/decade.json) · [逐拍 CSV](evidence/decade.csv) · [完整 VCD](evidence/decade.vcd)

以 q3…q0 为二进制数。第 1 拍复位，第 10 拍后为 9，第 11 拍回到 0。第 14 拍复位前仍为 2，沿后为 0，能定位错把同步复位写成即时清零的实现。十进制判定使用从零起步的可达状态。此例没有定义人为预置 10 至 15 的纠错行为。网表、向量、波形与程序均由项目原创，采用 MIT 许可；资料仅链接，没有分发课程题解或第三方模拟器源码。[许可](LICENSE)

## 实测与参照

- V0 对两个相互采样的寄存器分别按 ab、ba 更新。一次先取样再提交，结果均为 01；逐寄存器原地写回时分别塌缩到 00、11。可执行 `python3 evidence/v0.py` 复现。
- V1 实作带行号的依赖诊断、同沿取样、双相 CSV 和 VCD。六个标准库测试含三寄存器声明全部六种排列、十进制算术对照、纯组合、坏声明/坏时序、已有波形保护与 CLI。完整波形经第三方 PyVCD 0.4.1 实际逐时间戳读取，移位环 4 个信号、12 相位，计数器 18 个信号、34 相位，全部相等。可选互操作检查如下。只在复核第三方格式时需要安装 PyVCD。

```sh
python3 -m pip install pyvcd==0.4.1
python3 tests/read_wave.py evidence/ring.csv evidence/ring.vcd
python3 tests/read_wave.py evidence/decade.csv evidence/decade.vcd
```

|参照及接触方式|采用的能力|范围区别|
|---|---|---|
|阅读 Amaranth Simulator 的计数器和 VCD 测试台文档，并运行 0.5.8 的独立设计|刺激时钟和输入，同时导出输入、内部状态和输出|只支持单一理想上升沿，无异步事件或多时钟域。[Amaranth](https://amaranth-lang.org/docs/amaranth/latest/simulator.html)|
|阅读 Nand2Tetris Project 3 的 DFF、测试脚本和输出比对契约|用有状态网表配可观察、可手算的轨迹|使用平坦的单比特网表，没有总线、RAM 芯片层次或课程 HDL 兼容层。[Project 3](https://www.nand2tetris.org/project03)|
|阅读 PyVCD reader 文档并实际执行 0.4.1 tokenizer|从外部读回信号定义、时标和变化，核对未变化信号的保持|只导出已知的 0/1 标量，未建模 X、Z、门延时及硬件时序违例。[PyVCD](https://pyvcd.readthedocs.io/en/latest/vcd.reader.html)|

标准库仿真不连接真实硬件。文件中的 5 ns 半周期用于展开理想沿，可独立于设备时钟阅读。

## 把手算结果变成测试台

期待表只有四列：拍号、相位、信号名、预期位。可只记录关键观察点，也可乱序填写。运行时按真实仿真顺序报告最早分歧，同行给出 CSV 源行。沿后寄存器的错误还会指出那一沿实际采样的 D 源和值，组合门错误也会列出它的输入。完整轨迹和 VCD 在预期失败时仍可观察。期待表本身格式有误会返回 2。

```sh
python3 beat.py examples/decade.net examples/decade.json --expect examples/decade.expect.csv > trace.csv
python3 beat.py examples/decade.net examples/decade.json --expect examples/early-reset.expect.csv > trace.csv
```

第一条的八次观察都通过，返回 0。第二条刻意把高复位误读为立刻清零，返回 1。第 14 拍上升沿前是 130 ns，其中 q1 实际仍为 1；135 ns 时才变成 0。[正确期待](examples/decade.expect.csv) · [反例](examples/early-reset.expect.csv) · [实际诊断](evidence/early-reset.txt)

V2 的独立复核在 d1e26fc 检查六种门的 96 个沿前后读数、六种声明顺序的带输入移位环、循环见证和失败恢复，未发现需要修正的语义问题。[独立记录](../_lab/batches/20261201-43268cd3/reviews/P15-review.md)

V3 补上稀疏期待表。按第 1 拍沿后故意写错 b 的值，可得到 `b expected 0, got 1; sampled before-edge a=1`，测试也验证了乱序期待的首错、坏表保护和退出码。另用真实 Amaranth 模拟器建立完全不同的两个参考电路：四位数值加法加比较器，三位向量轮转。它与本工具两个 CLI 的逐拍输出在 256 拍、每个设计 512 个相位上完全一致。激励含连续复位、长计数和固定种子的零散复位；核对逻辑没有导入本工具的电路实现。可在独立 Python 环境复跑。

```sh
python3 -m pip install amaranth==0.5.8
python3 tests/hdl_reference.py
```
