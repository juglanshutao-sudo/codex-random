# Sketch Census · 64 个寄存器能数多远？

一个可离线复现的流基数实验。64 个字节记住每个桶里最大的前导零秩。面对 16 个不同元素，直接读出这些寄存器和用空桶数修正，结果截然不同。靠近 160 个元素时，同一修正在这组种子上的相对均方根误差反而升高。把哈希宽度缩至 10 位，还可以看到两个基数相差一倍的输入产生完全相同的寄存器。

## 从自己的数据开始

需要 Python 3.10 或更高版本，无第三方依赖。在本目录执行以下命令。输入文本每行一个无符号 64 位十进制整数，重复值代表同一元素。省略文件名时从标准输入读取。示例有八条记录、三个不同身份。

```sh
python -B census.py estimate examples/ids.txt
python -B census.py trial --seed 0 --width 10 --count 16384
python -B census.py replay evidence/study/trials.csv.gz --seed 7 --width 10 --count 8192
python -B -m unittest -v
```

输出中的 raw 是原始 HLL；small 是小范围分支后的估计；branch 说明采用 raw 或 linear。计数保留浮点值以检查误差。empty、saturated、register_hex 分别记录未触及寄存器数、达到最大秩的寄存器数和依桶序排列的 64 个寄存器字节。estimate 仅读取一次输入。trial 额外维护精确截断哈希集合以诊断信息损失，内存随不同哈希数增长。

## 重新生成研究数据

```sh
python -B census.py study my-study
cmp my-study/summary.csv evidence/study/summary.csv
```

my-study 必须是新目录。默认运行协议中的 64 个种子，产生 4,608 行逐次观察和 72 组汇总。使用 `--seeds 2` 可以快速演练。不同 Python 或压缩库版本可能改变压缩字节；可解压 CSV 核对数据内容。replay 会从原始整数键重算指定行，验证寄存器、精确计数、分支和两种估计。

| 文件 | 内容 |
| --- | --- |
| [预置协议](CHARTER.md) | 数据、种子、公式、判据和适用边界 |
| [研究结果](RESULTS.md) | 两项获支持的假设、一个被反驳的假设和机制解释 |
| [来源与取舍](SOURCES.md) | 三份一手材料及与实现的差异 |
| [原始试验](evidence/study/trials.csv.gz) | 长表，包含同一状态的两个估计与完整寄存器 |
| [指标汇总](evidence/study/summary.csv) | 每个哈希宽度、真实基数对应的偏差和误差 |
| [阶段记录](STAGES.md) | 阶段证据、审查版本及工作边界 |

作者编写的源代码、文档和生成数据采用 [MIT 许可](LICENSE)。外部资料由各自作者持权。

## 在相同快照上检验两端修正

```sh
python -B paired.py evidence/study/trials.csv.gz
python -B frontier.py study evidence/study/trials.csv.gz my-frontier
python -B frontier.py estimate --width 10 examples/ids.txt
```

frontier 的 estimate 输出保留原始 HLL 和小范围修正，并新增 Ertl 读数、完全饱和状态与由输入约束决定的上下限。study 在新目录写出逐种子 estimates.csv 和 groups.csv。列名 all 表示全部种子，common 表示 Ertl 返回有限数值的共同子集。只要组内至少一个样本的所有寄存器都已饱和，Ertl 在全体上的 RMSE 就留空；n=0 时使用 mean_estimate。见[扩展方案](EXTENSION.md)与[研究结果](RESULTS.md)。可选制图命令为 `python -B plot_frontier.py evidence/frontier/groups.csv figure.png`，仅此命令依赖 Matplotlib。

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P02/)
