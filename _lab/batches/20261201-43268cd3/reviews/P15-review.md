# P15 同步电路独立复核

P10 负责人审查 git archive d1e26fcb05f5c6aff55e9790bbfd056f2117b8ec，在冻结目录以 Python 3.12、PyVCD 0.4.1 执行。所有自编探针经命令行读写文件，预期时序不调用被审查的解析或求值方法。

## 基线与档案

在项目根运行：

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/read_wave.py evidence/ring.csv evidence/ring.vcd
python3 -B tests/read_wave.py evidence/decade.csv evidence/decade.vcd
```

6 个测试通过。PyVCD 读回移位环 4 根信号、12 个相位、最后下降沿 60 ns；十进制例 18 根信号、34 个相位、最后下降沿 170 ns。两份与 CSV 一致。

## 额外独立算例

- 纯组合网表将每根输入声明放在门声明之后。遍历 x、y、z 的全部 8 组 0/1 输入，同时求 not(x)、and(x,y)、or(x,y)、xor(x,y)、buf(y)、mux(z,x,y)，对 before/after 各读一遍。96 个输出位与 Python 布尔真值逐个相等。
- 反馈网表定义 d = c xor u，e = hold ? a : d，(a,b,c) 同沿采样 (e,a,b)，初态 (1,0,0)。用 (u,hold) 序列 (0,0)、(1,0)、(1,1)、(0,1)、(0,0)、(1,0)、(0,0) 激励，分别用 6 种寄存器声明次序执行 `python3 beat.py chip.net ticks.json --vcd output.vcd`。另以 Python 元组并行赋值作参考模型。以 PyVCD tokenizer 重开每次产生的文件，累积标量变化并补齐未变的位，0 至 70 ns 的 15 个时间戳与参考的 8 根信号逐项一致，所有 CSV 行的寄存器和组合门也相同。
- 构造行 1 为下游 tail，行 2、3 为互相依赖的 n、m。命令返回 2、没有 CSV，错误精确闭合为 `n(line 2) -> m(line 3) -> n(line 2)`。把单比特输入改成 JSON false 或数组同样返回 2；读回原有 VCD 字节仍然完整。

本轮未发现阻碍已声明单时钟、二值模型使用的问题。外部 VCD 核对了信号与时标，未进行硬件时序测量。
