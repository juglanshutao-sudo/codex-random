# P15 V3 稀疏测试台最终复验

P10 负责人从 b3061d7 归档解包。标准库 9 项测试全部通过。独立运行 Amaranth 0.5.8 的数值计数器和向量轮转参考，对两个通过 CLI 运行的设计各比对 256 拍、512 个沿前后相位，计数器 4 位、移位环 3 位完全相同。参考实现单独建立 HDL 模型，没有导入待测的电路求值器。

## 实际用户流程

从项目目录运行：

```sh
python3 -B -m unittest discover -s tests -v
python3 tests/hdl_reference.py
python3 beat.py examples/decade.net examples/decade.json --expect examples/decade.expect.csv --vcd counter.vcd > ok.csv
python3 beat.py examples/decade.net examples/decade.json --expect examples/early-reset.expect.csv --vcd counter.vcd > wrong.csv
cmp ok.csv wrong.csv
cmp counter.vcd evidence/decade.vcd
```

正确表返回 0，预期过早复位的表返回 1，报告第 14 拍沿前 130 ns 的 q1 实际 1、预期 0。两次输出的完整 CSV 完全相同，失败时的 VCD 与提交中的计数器波形完全相同。

## 独立设计与失败恢复

另写同步反馈网表 `a[0] ← d, b[1] ← a, d = a xor u`（方括号为初值），输入 u 依次取 1、0、1。独立手算 (a,b,d) 的六个相位依次为 011、100、101、111、110、011。CLI 的六行都相同。

先把第 3 拍观察写在表首，第 1 拍沿后故意把 a 写为 0。程序在 5 ns 首先报“a expected 0, got 1; sampled before-edge d=1”。该拍沿后 d 已是 0，错误说明确实取了沿前 D。改为故意写错沿后 d，见证改为“xor(a=1, u=1)”，其输入取自沿后。再放入重复观察，返回 2，CSV 为空，已有 VCD 逐字节保留。修正后同一路径重跑返回 0；PyVCD 重新打开 5 个信号、6 个相位与最后一次 30 ns 下降沿，均和 CSV 一致。额外验证把期待文件的硬链接作为 VCD 输出时返回 2，期待文件完整。

本轮对三种退出码、诊断顺序、失败文件及修正重跑均通过。模型及外部 HDL 对照均在软件环境下运行。
