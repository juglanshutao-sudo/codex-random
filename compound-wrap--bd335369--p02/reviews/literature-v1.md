# P02 独立评审 · 问题与已有工作

评审人 /root/research_literature；批次 20261202-bd335369。评审冻结提交 `d48e44cf2d92abd3c45cb44c0be852e6b7fa931c`，用 `git archive` 解出该子树后在 /tmp 独立运行。主实验获支持。用户可输入的极端参数暴露了一个错误的截断上界。

## 文献边界

Embrechts 与 Frei 第 2 节式 (4)–(5) 以频数概率母函数在 f₀ 的值初始化递推。代入 Poisson 得 g₀=exp[λ(f₀−1)]，和源码的零幅值处理一致。该文图 1 用经格点化的连续幅值，θ≈20/M 是该文的经验尺度。此处用有限整点步幅、直接 DFT、固定前缀及逐个供给桶来度量误差，各种倾斜因子的结果限于此设定。[Embrechts 与 Frei 原文](https://people.math.ethz.ch/~embrecht/ftp/PanjerVsFFT.pdf)

更直接的先行工作是 Grübel 与 Hermesmeier（1999），第 202 页定义的 V_N 将同余类 n+jN 的质量相加，全文研究复合分布的折回误差与指数倾斜。因此本作的新材料是逐桶账单、整数小例和过度倾斜的数值失效证据。折回机制及通过改变测度抑制它的方法，均已有直接研究。[原始论文，第 197–214 页](https://doi.org/10.2143/AST.29.2.504611)

## 复跑与发现

`python -B verify.py` 和 `python -B run.py sweep --out /tmp/bd335369-lit-r1/p02-rerun` 得 162 格、H1/H2 均通过，25/25 个有分辨力的配对改善至少十倍，27/27 组出现过度倾斜的大的末桶残差。最差末桶残差为 −2.88229，条件卷积与递推最大差 3.584e−16。此项目输出为 JSON、CSV、终端账单。

合法输入的零桶给出 **`omitted <= 0`**。终端不等式为假，影响程序本来承诺的单桶遗漏质量界。在项目目录运行：

```sh
python -B run.py inspect --mass 128:1 --rate 1 --length 2 --keep 1 --tilt 64 --bucket 0 --json /tmp/bd335369-lit-r1/high-stride.json > /tmp/bd335369-lit-r1/high-stride.txt
head -2 /tmp/bd335369-lit-r1/high-stride.txt
```

输出 `count_limit=16`、`reference_last=2048`。N=17 即有未计的总幅值 2176，属于零桶同余类，其加权贡献为 exp(−1−4096·17)/17!，用 Python Decimal 三十位求得 1.66445905326499500343688148828e−30256，严格大于零。README 提到了下溢，但 CLI 对读者给出的是确定的不等式，JSON 的 `omitted_wrap_bound` 也是 0。建议在正上界下溢时提供能保持上界意义的表示（如对数加下溢状态或安全的向上界），同时保留数学上真正为零的情形。修正应覆盖这条 CLI 和 JSON 输出。
