# 隐态轨记 · 产品实审通过

项目 20261201-8c7d55fa-P12，作者版本 0.3.0。评审任务 `/root/research_method`，UTC 2026-12-02，冻结提交 `7d12f64f1f3e9fc803f3b6293674a8f21badf4dd`。以 `git ls-tree -r` 核对路径，并按 Git blob 算法逐文件重新散列，对应内容复制到隔离临时目录后运行。 环境为 Linux x86_64、glibc 2.41、CPython 3.12.14、NumPy 2.3.5，独立密度核对使用 SciPy 1.17.0。

## 训练、复载及实际审核

在临时副本完成下列操作。测试 7 项通过；32 条短路径的穷举测得对数似然、边缘后验及转移计数的最大绝对误差分别为 8.9×10⁻¹⁶、1.1×10⁻¹⁶、8.9×10⁻¹⁶。运行 demo、冻结研究和失配筛查后，逐目录 `diff -rq` 与对应 evidence/demo、evidence/study、evidence/v3 比较全部返回 0。

```sh
python -B -m unittest discover -s tests -q
python -B demo.py review-demo
python -B motion_states.py train examples/steel-train.csv review-steel-model.json
python -B motion_states.py decode review-steel-model.json examples/steel-holdout.csv review-steel-decoded
python -B study.py run review-study
python -B stress.py review-stress --model review-demo/model.json --trials evidence/study/synthetic-trials.csv
python -B motion_states.py calibrate review-demo/model.json evidence/v3/calibration.csv review-normal.json
python -B motion_states.py decode review-demo/model.json examples/compressor-holdout.csv review-screened --reference review-normal.json
```

训练模型写盘后由新的进程复载。在 192 点模拟压缩机班次中生成 39 个待查点。比较审核前后逐点证据，唯一修改的有效状态为 tick 4 的 1→0，当点原始 Viterbi/MAP 均保留为 1，后验为 [0.399413, 0.594834, 0.005753]。审核人、日志依据随该点记录；区段汇总由 [52,112,28] 变为 [53,111,28]。另用 39 个独立参考班次校准并复载，当前班次得到秩值 0.20，阈值 0.10 下无整班警示。新筛查组正常、时间独立、量程移位条件的警示数分别为 3/30、30/30、30/30。

## 钢厂来源与留出证据

使用本机已有 UCI 原 ZIP；SHA-256 为 `d82d28b33780ff1582507fcf08ae764ff648af459d58234370c551e62aadeaef`，与来源记录吻合。独立用 datetime 解开归档内日期，逐日以午夜加上 15 分钟乘 tick 比对 Usage_kWh 文本，训练 1344 条、留出 672 条全部对应。训练与留出各日 96 点，两个区间依次为 1 月 1–14 日和 15–21 日。另逐一验证 manifest 内五个输入散列。重新拟合的钢厂 HMM 参数与交付模型一致，状态均值为 4.26185、33.76012、110.78182 kWh。

从保存模型的均值、方差、初始与转移概率出发，逐日独立用 `scipy.stats.norm.pdf` 求发射密度，每点缩放前向概率并累加尺度因子的对数；GMM 每点重置到固定混合权重。七日逐项与原始 CSV 的差均小于 5×10⁻¹³，每点均值分别为 −3.96171685、−4.75533442，七日均为 HMM 较高。1 月 19 日模型复载后报告 15 个待查点，三状态计数 [0,54,42]。这组钢厂评估缺乏设备真值，验证内容是按公开标签日期组织后的留出密度和抽查队列。模拟压缩机的正确率及日志纠正另有生成真值。[数据出处](https://doi.org/10.24432/C52G8C) · [实际留出结果](../evidence/study/steel-days.csv)

## 自建异常和区间校正检查

用同一训练模型运行 `motion_states.py decode`。依次给序列 A 采样号 7、9，返回 2 并提示期望 8；将观测改为 nan，返回 2 并指出行 2 无效。混合序列 A(7,8) 和 B(−1,0) 交错排入 CSV，可正确恢复两个独立班次。将同一审核决定重复两行，以及用阈值 0.90 复用由 0.80 导出的审核决定，两种情况均返回 2，分别指出区段重叠、来源不符；均未生成输出目录。读过 engine、records、calibration 的状态、来源校验和写出逻辑，实际行为与记录相符。[审核实现](../records.py) · [统计实现](../engine.py)
