# Soliton Post · 喷泉邮局

一封信拆成 k 个源块后，每个邮包只装若干块的逐字节异或值。删去部分邮包，收件人仍有机会拼回原文件。这个小实验让通信课程学生在同一条丢包轨迹上改变分布、观察解码停在哪一步，然后亲自核对还原字节。

**试一次。** Python 3.10 或更高版本，收发、研究与测试只用标准库。在本目录运行：

```sh
python3 post.py send examples/letter.bin /tmp/sent.json --k 24 --count 64 --seed 7
python3 post.py erase /tmp/sent.json /tmp/mail.json --loss .23 --seed 11
python3 post.py receive /tmp/mail.json /tmp/letter.bin
cmp examples/letter.bin /tmp/letter.bin
```

示例含中文、NUL 和非 UTF-8 字节。实际发出 64 包，收到 55 包，单块方程从 5 个开始，最后解出 24 块，恢复 167 字节。[预制邮袋](examples/received.json) 可直接交给 receive。失败时返回 2，报告原因并保留既有输出文件；格式、摘要或输入参数错误返回 1。发送时可选 `--mode robust|ideal|fixed-mix|cycle`，`--start` 使同一文件、k、模式、种子的序列能从指定包号继续生成。擦除按种子和绝对包号定位，同一封信拆成多段、打乱顺序或单次寄送，使用相同丢包率与种子会保留完全相同的包号；更换种子可模拟另一条轨迹。

## 固定发送截止点时，谁能读到整封信？

每格 96 个预定种子（0–95），逐字节比较成功数如下。理想和稳健版本都用同一个剥离器。

| k | 独立丢包率 | 发包数 | 稳健 | 理想 | 固定混合 | 顺序循环 |
|---:|---:|---:|---:|---:|---:|---:|
|8|0%|10|28|34|29|96|
|24|30%|36|2|8|2|0|
|64|10%|128|87|72|43|55|
|64|30%|80|0|0|0|0|

预设 H1 在 k=64、丢包率 10%、发 128 包时获得支持。共同成功和共同失败之外，18 对只有稳健成功，3 对只有理想成功，配对成功率差 15.625 个百分点，精确双侧 McNemar p=0.00149。稳健平均每个发送批次做 638.9 次符号异或，理想为 476.3 次。k=8 无丢包、发 10 包时，稳健落后理想，顺序循环全部成功。这个反例限定了适用范围。27 个实验条件各有四个方案，共 108 个方法行。上述 H1 是一个预设配对比较，其余 26 个条件与其他方案比较均为描述性。H2 的三行满秩停滞证人在 [V0 记录](evidence/v0/probe.txt)。

**解码为什么失败？** 每条独立方程最多约束一个未知块。收得少于 k 条记作 `too_few`。收到至少 k 条但 GF(2) 秩不足记作 `rank_deficient`。满秩却没有能继续释放的度一行记作 `peel_stall`。在 H1 的 9 次稳健失败里，9 次都是满秩停滞。k=64、30% 丢包、发 80 包时，96 条轨迹有 92 条收不到 64 包，剩余 4 条在四种方案下均欠秩。

## 改变解码器，结论还成立吗？

![左图给出 27 个条件中稳健相对理想多恢复的封数，右图比较四种方案在预设条件中由线性回代额外恢复的封数](evidence/finite-recovery.png)

剥离条件下，稳健分布在 27 个场景中赢 3 个、平 4 个、输 20 个。预设条件正是其中一个优势场景。允许满秩时对同一批包做 GF(2) 回代，稳健恢复 96/96，理想恢复 92/96，差距从 15 封缩到 4 封。解码器额外救回的 9 和 20 封都通过逐字节检查。全部 10,368 次传输中，线性解码共多救回 1,934 个完整文件。该补充试验在主实验结束后设计。

以下三包只涉及三个字节。每个方程至少有两个未知量，剥离起不了步。改用混合解码器，会得到 `58 00 ff`：

```sh
python3 post.py receive examples/stalled.json /tmp/soliton-witness.bin
# 上条命令应返回 2，报告 peel_stall
python3 post.py receive examples/stalled.json /tmp/soliton-witness.bin --decoder hybrid
cmp /tmp/soliton-witness.bin examples/witness.bin
python3 rescue_study.py --out /tmp/soliton-rescue
cmp evidence/recovery.csv.gz /tmp/soliton-rescue/recovery.csv.gz
```

两个解码器都检查增广方程的一致性；即使剥离从未启动，系数相消而负载非零也会报告输入错误。混合解码器额外使用同一增广基按枢轴从低到高回代；只有满秩才写出完整文件。`peeled` 始终表示剥离阶段找到的块数。逐试验补充表保留成功恢复文件的 SHA-256。[解码器逐格比较](evidence/recovery-summary.csv) · [逐种子与摘要](evidence/recovery.csv.gz)

## 复现与测量

```sh
python3 -B -m unittest -v tests cli_tests
python3 study.py --out /tmp/soliton-study --trials 96
cmp evidence/summary.csv /tmp/soliton-study/summary.csv
python3 -c 'import gzip,itertools; print("".join(itertools.islice(gzip.open("evidence/trials.csv.gz", "rt"), 5)))'
```

块数取 8、24、64，丢包率取 0、10%、30%，额外发送比例取 25%、50%、100%。发送量为 ceil(k×(1+额外比例))。各模式共享输入、发送数、包大小与丢包位置，所以同一格的实际接收开销 (received−k)/k 逐个种子完全相同。原始表保留每个结果，包括失败。每次成功均经 SHA-256 和完整字节比较。固定混合为 25% 单度、75% 三度（度数至多 k），顺序循环逐块重复；两者都能自行启动。稳健分布固定 c=δ=0.1，取 floor(k/R) 为离散尖峰，其余公式与参照在[立项研究](evidence/v0/research.md)。发送器使用同宽的掩码与负载，额外异或数单列。JSON 是可检查的邮袋封装，本实验未计文件容器文本开销，也未测网络吞吐或实际无线衰落。

每包包含序号、固定宽度系数位图和定宽负载。校验和、原始长度、块数、宽度作为可靠清单随邮袋送达。剥离使用相邻方程索引，每解出一个块就从使用它的方程中消去；独立 GF(2) 消元计算系数秩提供诊断。可选的图表重绘脚本 plot_results.py 需要 Matplotlib。研究版本针对独立擦除；数据摘要仅用于核验最终文件，不能认证来源。

[108 格结果](evidence/summary.csv) · [10,368 条原始记录](evidence/trials.csv.gz) · [运行输出](evidence/study.txt) · [测试记录](evidence/tests.txt) · [研发记录](STAGES.md)

项目 20261202-0c9c263bc407-P01，独立负责人 /root/p01，类别 F。目录 soliton-post--0c9c--p01。验收要求为任意二进制端到端恢复、失败分型、配对实验及独立复现。三个参照的取舍、假设和历史条目差异保存在立项研究中。
