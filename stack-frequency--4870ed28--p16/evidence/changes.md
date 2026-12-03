# V1 独审至 V3 的复查记录

独审基线为 `5781478bd8069e9e9443bf4ad22f028f373effce`。评审用独立状态搜索编码器及区间二分解码器交叉复算，再提出窗口诊断和模型位成本两项要求。[独立审查](../../_lab/batches/20261202-4870ed28/reviews/systems/P16/review.md)

## V2 · 回放边界与方向

V1 对 24 字节演示帧请求从第 25 字节开始的窗口，退出成功，返回空数组。零步请求也返回相同数组。V2 记录请求、夹取之后的实际半开区间、方向、状态和步数。编码方向从相同帧的解码步骤逆推，逐次给出实际吐字节次序，模型由帧提供。

```sh
python3 -B run.py trace examples/bits.rns --start 25 --steps 1
python3 -B run.py trace examples/bits.rns --start 7 --steps 3 --direction encode
python3 -B tests/windows.py
```

第一条的窗口状态是 `past_end`，实际区间 [24,24)。第二条返回索引 9、8、7。测试对两字节同次吐出的两个不同字节逐个复算，走完整个逆过程后复原原帧首态和整个边流。[V1 实测片段](v2-before.txt) · [V2 五个窗口](v2-windows.txt) · [V2 两组回归结果](v2-tests.txt)

## V3 · 字段占位与模型信息量

V1 演示只报告固定开销、频率表和边流字节。独审能从四档参考帧算出模型理想位数，V3 将这一计算接入 `trace` 和独立 `cost` 命令，另外给出真实五项位成本、零阶经验熵、模型相对经验分布的额外位数，以及状态相对种子的长度增量。逐一复算评审种子样本的四档精度，另测 UTF-8 记录与源码。

```sh
python3 -B run.py cost examples/shift.rns
python3 -B tests/study.py
python3 -B tests/cost_native.py
python3 -B -m unittest discover -s tests -p '*.py' -v
```

C99 对照的编码端试算候选状态，逐次缩短前缀直到编码结果落入范围；解码端直接扫描各符号的区间上界。Python 生成空输入、全字节集、UTF-8 文本和 Python 源码的共 12 个帧，C 均还原原文。C 反向生成精度 15 的外部模型帧，Python 解出 47 字节并复核 34 次双字节补读。交换帧的模型理想信息量为 608.764987 位，与按各符号计数独立求和的结果一致。改原文 CRC 并重算外层 CRC 后，两套读取器均拒绝，`cost` 和越界的编码方向 `trace` 均返回 2，未输出结果 JSON。

只需 C 编译器即可手动复验以下过程，示例在当前目录写入三个输出文件。

```sh
cc -std=c99 -O2 -Wall -Wextra -Werror tests/native.c -o native-check
./native-check read < examples/shift.rns > native-shift.txt
cmp examples/shift.txt native-shift.txt
printf '\000\013\057\377' | ./native-check emit > native-frame.rns
python3 -B run.py cost native-frame.rns
```

[独审原始测量](../../_lab/batches/20261202-4870ed28/reviews/systems/P16/raw.txt) · [V1 演示](v1-demo.txt) · [V3 演示](demo.txt) · [V3 测量](v3-study.txt) · [完整回归输出](v3-tests.txt)
