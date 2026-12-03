# 包络线何时偏离原调制波 · 交付与复验

并列计算 FFT 包络、带符号谱线和已知频率拟合，测量载波交界附近的有限窗误差。

生成交界实验，比较两条近零下侧带在不同观测时长下的差别。

[演示或可用原件](../evidence/v3/boundary.svg) · [验证材料](../evidence/v3/boundary.csv) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
node cli.js boundary --out near-dc
```

复验命令为 `python3 verify.py --scipy`。依赖及可选工具见项目 README。

## 范围与评审

数字信号来自已知调幅模型。拟合相位、采样窗和采样率会改变结果，未采集模拟硬件信号。

[问题与已有工作](../../_lab/batches/20261202-aab35e60dc/reviews/final-sources.md) · [方法与实现](../../_lab/batches/20261202-aab35e60dc/reviews/final-method.md) · [复现与反例](../../_lab/batches/20261202-aab35e60dc/reviews/final-replay.md)。初轮记录见 [V1 方法复核](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-method.md) · [V1 独立复算](../../_lab/batches/20261202-aab35e60dc/reviews/p04-replay.md) · [V1 文献与问题](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-sources.md)。

## 立项依据

[Bedrosian，A Product Theorem for Hilbert Transforms](https://www.rand.org/pubs/research_memoranda/RM3439.html) · [SciPy hilbert](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.hilbert.html) · [SciPy envelope](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.envelope.html)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
