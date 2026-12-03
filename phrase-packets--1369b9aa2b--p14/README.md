# 短语分包台 · Phrase Packets

读一包继电器状态时，怎样分清“真的收到两个 hold”和“码本里的三个 hold”？这里有一个 13 字节的包。最后一个编号代表三个 hold，帧头声明原文有 64 个符号，接收端因此保留其中两个。命令行可重建码本、写出二进制帧、解码，并逐短语回放。

## 运行

Python 3.9+，仅使用标准库。在本目录执行以下命令。输入模型和消息使用 UTF-8 JSON，帧为二进制文件。

```sh
python3 -B packets.py book examples/relay-model.json
python3 -B packets.py encode examples/relay-model.json examples/relay-window.json relay.pp
python3 -B packets.py decode examples/relay-model.json relay.pp
python3 -B packets.py replay examples/relay-model.json relay.pp
python3 -B packets.py encode --bound examples/relay-model.json examples/relay-window.json relay.bound.pp
python3 -B packets.py replay --bound examples/relay-model.json relay.bound.pp
python3 -B -m unittest -v
```

示例为手工构造的 64 次继电器采样，符号 hold、rise、drop 表示保持、上升沿、下降沿。共享权重为 12、3、1。权重之比提供独立同分布模型。用户可向消息数组写入自定义字符串，每个元素占一个源符号。文件已附[实际的二进制帧](examples/relay-window.pp)，可直接传给 decode 或 replay。

| 同一条 64 符号消息 | 帧头 | 净荷 | 对齐 | 总字节 | 帧位/源符号 |
|---|---:|---:|---:|---:|---:|
| Tunstall，23 个三位编号 | 32 | 69 | 3 | 13 | 13/8 |
| 每个符号 2 位 | 32 | 128 | 0 | 20 | 5/2 |

replay 的每行列出原文区间、帧内位区间、编号、实际接收符号和尾部补齐符号。所有区间从零起，右端开区间。最后的编号 000 占帧位 [98,101)，对应原文 [62,64)。码本给出的长期净荷率为 48/37 位/源符号，要求源符号独立且权重与真实分布一致。短包可直接读回放中的总帧率，空消息该项为 null。两列成本均假定通信双方已共享字母表，Tunstall 双方还须共享权重、排序和码宽。[完整回放](evidence/relay-replay.json)

## 接收时核验模型

加上 `--bound` 可在解析第一个编号前核验有序模型。发送与接收双方使用相同的格式参数。已有裸帧继续用默认命令解读。可先用 `python3 -B packets.py book --bound examples/relay-model.json` 查看本地标记。

| 64 符号示例 | 格式位 | 模型标记位 | 源长度位 | 净荷位 | 对齐位 | 字节 |
|---|---:|---:|---:|---:|---:|---:|
| 带标记的 Tunstall | 8 | 64 | 32 | 69 | 3 | 22 |
| 带相同外层的逐符号基线 | 8 | 64 | 32 | 128 | 0 | 29 |

这个例子节省的净空间为 7 字节，携带模型标记需另付 9 字节。与仅花 20 字节的裸逐符号帧相比，带标记的 Tunstall 帧占 22 字节。回放中的所有位偏移均从整个文件开头算起，首个短语从第 104 位开始。实际绑定文件与回放均已附上。[22 字节样例](examples/relay-window.bound.pp) · [带标记的回放](evidence/relay-bound-replay.json)

bound-v1 依次发送一字节 B1、模型摘要的前八字节、完整裸帧。模型摘要使用 SHA-256，输入按以下次序拼接。

1. ASCII 字串 `PhrasePackets/model/1` 与一个零字节。
2. 一字节编号宽度、一字节字母表长度。
3. 对每个有序词元，写四字节大端 UTF-8 字节数、UTF-8 原始字节、两字节大端权重。所有权重预先除以其最大公约数。标记区分码宽、相对权重、顺序和词元内容。JSON 排版以及权重的整体缩放产生相同标记；词元保持原始 Unicode 标量序列。

标记用于发现意外模型错配。64 位截断摘要存在碰撞概率，且未对消息内容签名。严格接收绑定帧时显式传入 `decode --bound` 或 `replay --bound`；接收端按约定格式解读，不会尝试自动降级。

## 帧与码本约定

1. 模型是带有 bits 与 alphabet 的对象，alphabet 按先后排列 [符号, 正整数权重]。支持 1–6 位编号、2 至 2^bits 种互异非空字符串，单个权重范围 1–65535。这一教学实现将短包及码本装入内存。
2. 从空根起，将概率最高的叶展开成完整的一层子女，概率相等时按输入字母表次序逐符号比较。增加下一层会超出编号预算时停止。按相同的短语字典序从 0 编号，剩余的大编号保留。所有构树比较均为有理数的精确运算。
3. 帧头是无符号大端 32 位源符号数。读原文走树，每到叶写一个定宽编号，随后回到根。仅在消息结束且还有部分短语时，用字母表第一个符号反复补至叶。所有编号高位先写，最后一字节低位补零，空消息只有四个零字节。
4. 接收端按编号查词，达声明长度即停止，检查补齐的每一个源符号、对齐位与剩余字节。0–7 个零对齐位可能与零号短语的比特相同，线上按帧头唯一解释。裸帧依赖预共享模型。两种格式都按单帧读到文件结尾，合法净荷位翻转可能产生不同合法消息。

可用 `python3 -B packets.py decode examples/relay-model.json examples/relay-reserved.pp` 检查错误路径。该五字节包在第 32 位使用了保留编号 7，命令应返回状态码 2，诊断写到标准错误。

## 验证与版本

V0 固定手算词表 AAA、AAB、AB、B，独立检验尾部约定。长度 0–8 的 511 条消息都成功回读，对每个长度再扫描全部 256 种单字节净荷，与编码器像集逐项比对。A、AA、AAA 拥有相同净荷，帧头将它们区分。[实验程序](experiments/v0_finite.py) · [原始计数](evidence/v0_finite.json)

V1 引入通用构树器、独立按位解码、逐短语回放与逐符号基线。验收覆盖二元至长度 8、三元至长度 5 共 875 条消息，独立枚举 429 棵二元满树与 12 棵三元满树核对最优期望深度。另有手算帧、平局、保留编号、截断、非规范尾短语、非零对齐位及多余整字节用例。[测试](test_packets.py) · [验收记录](evidence/v1.txt)

V2 修复独立评审复现的输入覆盖。encode 遇到输出与任一输入同名、同硬链接或同符号链接时返回状态码 2；更新已有独立输出时先在同目录写临时文件，刷盘、关闭后原子替换。对独立输出的符号链接更新其目标。故障注入覆盖刷盘中断与替换失败，两次都保留原输出。[独立评审](../_lab/batches/20261202-1369b9aa2b/reviews/P14/root-v1.md) · [V2 验证](evidence/v2.txt)

V3 的手算源 ABBAAAB 分成 AB / B / AAA / B，净荷十六进制 B3。给同一裸帧误用符号名对调的模型，会读出 BAABBBA。绑定命令在读取净荷前报告两份模型标记，并以 2 退出。可运行 `python3 -B experiments/v3_witnesses.py` 重做该对照与截断实验。[命令实测](evidence/v3-witnesses.json) · [V3 验证](evidence/v3.txt)

## 参考与许可

- 读 Drmota、Reznik、Szpankowski 论文第 2、4 页。完整树允许最后一段为叶的前缀，所有叶概率和为一；我们的补尾、编号和封装由本项目定义。[论文](https://www.cs.purdue.edu/homes/spa/papers/tunstall10.pdf)
- 逐段检查 dit 的 tunstall、encode、decode 与 rate。源码显示按容量展开、定长切片解码，以及结尾在内部结点时抛错的具体工作流。本项目额外处理有限消息，采用自己的平局和编号规则，文件格式独立。[dit 源码](https://docs.dit.io/en/latest/_modules/dit/coding/tunstall.html)
- 读 Arimura 2018 年的期刊摘要。其区分 b/E[L] 与 E[b/L]，前者是本工具的长期净荷率。本项目记录实测包成本，没有实现论文的另一种编码树。[论文摘要](https://www.jstage.jst.go.jp/article/transfun/E101.A/1/E101.A_249/_article)

代码、实验与合成示例为本项目原创，按 MIT 许可发布。参考材料版权归各自作者。[许可证](LICENSE)
