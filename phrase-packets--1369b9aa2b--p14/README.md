# 短语分包台 · Phrase Packets

读一包继电器状态时，怎样分清“真的收到两个 hold”和“码本里的三个 hold”？这里有一个 13 字节的包。最后一个编号代表三个 hold，帧头声明原文有 64 个符号，接收端因此保留其中两个。命令行可重建码本、写出二进制帧、解码，并逐短语回放。

## 运行

Python 3.9+，仅使用标准库。在本目录执行以下命令。输入模型和消息使用 UTF-8 JSON，帧为二进制文件。

```sh
python3 -B packets.py book examples/relay-model.json
python3 -B packets.py encode examples/relay-model.json examples/relay-window.json relay.pp
python3 -B packets.py decode examples/relay-model.json relay.pp
python3 -B packets.py replay examples/relay-model.json relay.pp
python3 -B -m unittest -v
```

示例为手工构造的 64 次继电器采样，符号 hold、rise、drop 表示保持、上升沿、下降沿。共享权重为 12、3、1。权重之比提供独立同分布模型。用户可向消息数组写入自定义字符串，每个元素占一个源符号。文件已附[实际的二进制帧](examples/relay-window.pp)，可直接传给 decode 或 replay。

| 同一条 64 符号消息 | 帧头 | 净荷 | 对齐 | 总字节 | 帧位/源符号 |
|---|---:|---:|---:|---:|---:|
| Tunstall，23 个三位编号 | 32 | 69 | 3 | 13 | 13/8 |
| 每个符号 2 位 | 32 | 128 | 0 | 20 | 5/2 |

replay 的每行列出原文区间、帧内位区间、编号、实际接收符号和尾部补齐符号。所有区间从零起，右端开区间。最后的编号 000 占帧位 [98,101)，对应原文 [62,64)。码本给出的长期净荷率为 48/37 位/源符号，要求源符号独立且权重与真实分布一致。短包可直接读回放中的总帧率，空消息该项为 null。两列成本均假定通信双方已共享字母表，Tunstall 双方还须共享权重、排序和码宽。[完整回放](evidence/relay-replay.json)

## 帧与码本约定

1. 模型是带有 bits 与 alphabet 的对象，alphabet 按先后排列 [符号, 正整数权重]。支持 1–6 位编号、2 至 2^bits 种互异非空字符串，单个权重范围 1–65535。这一教学实现将短包及码本装入内存。
2. 从空根起，将概率最高的叶展开成完整的一层子女，概率相等时按输入字母表次序逐符号比较。增加下一层会超出编号预算时停止。按相同的短语字典序从 0 编号，剩余的大编号保留。所有构树比较均为有理数的精确运算。
3. 帧头是无符号大端 32 位源符号数。读原文走树，每到叶写一个定宽编号，随后回到根。仅在消息结束且还有部分短语时，用字母表第一个符号反复补至叶。所有编号高位先写，最后一字节低位补零，空消息只有四个零字节。
4. 接收端按编号查词，达声明长度即停止，检查补齐的每一个源符号、对齐位与剩余字节。0–7 个零对齐位可能与零号短语的比特相同，线上按帧头唯一解释。该格式没有模型标识、校验和或多帧容器，合法位翻转可能产生不同合法消息。

可用 `python3 -B packets.py decode examples/relay-model.json examples/relay-reserved.pp` 检查错误路径。该五字节包在第 32 位使用了保留编号 7，命令应返回状态码 2，诊断写到标准错误。

## 验证与版本

V0 固定手算词表 AAA、AAB、AB、B，独立检验尾部约定。长度 0–8 的 511 条消息都成功回读，对每个长度再扫描全部 256 种单字节净荷，与编码器像集逐项比对。A、AA、AAA 拥有相同净荷，帧头将它们区分。[实验程序](experiments/v0_finite.py) · [原始计数](evidence/v0_finite.json)

V1 引入通用构树器、独立按位解码、逐短语回放与逐符号基线。验收覆盖二元至长度 8、三元至长度 5 共 875 条消息，独立枚举 429 棵二元满树与 12 棵三元满树核对最优期望深度。另有手算帧、平局、保留编号、截断、非规范尾短语、非零对齐位及多余整字节用例。[测试](test_packets.py) · [验收记录](evidence/v1.txt)

## 参考与许可

- 读 Drmota、Reznik、Szpankowski 论文第 2、4 页。完整树允许最后一段为叶的前缀，所有叶概率和为一；我们的补尾、编号和封装由本项目定义。[论文](https://www.cs.purdue.edu/homes/spa/papers/tunstall10.pdf)
- 逐段检查 dit 的 tunstall、encode、decode 与 rate。源码显示按容量展开、定长切片解码，以及结尾在内部结点时抛错的具体工作流。本项目额外处理有限消息，采用自己的平局和编号规则，文件格式独立。[dit 源码](https://docs.dit.io/en/latest/_modules/dit/coding/tunstall.html)
- 读 Arimura 2018 年的期刊摘要。其区分 b/E[L] 与 E[b/L]，前者是本工具的长期净荷率。本项目记录实测包成本，没有实现论文的另一种编码树。[论文摘要](https://www.jstage.jst.go.jp/article/transfun/E101.A/1/E101.A_249/_article)

代码、实验与合成示例为本项目原创，按 MIT 许可发布。参考材料版权归各自作者。[许可证](LICENSE)
