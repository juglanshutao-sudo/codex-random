# 虚部示踪仪 · 交付与复验

沿表达式传播微小虚部，找出实轴结果相同的程序从哪一步开始给出不同斜率。

把 α 设为 1，在 x=2 比较真导数 4 与稳定估值 5，再切到离轴方向商。

[演示或可用原件](../evidence/v3/nonzero-error.png) · [验证材料](../evidence/alpha-grid.csv) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
node cli.js point --case tilted --x 2 --alpha 1 --k 20
```

也可在浏览器打开同目录的 `index.html`。

复验命令为 `python3 verify.py`。依赖及可选工具见项目 README。

## 范围与评审

结论针对给出的表达式和步长。指数函数端点的最后一位可随运行库变化，小步长会放大中心差分的差别。

[问题与已有工作](../../_lab/batches/20261202-aab35e60dc/reviews/final-sources.md) · [方法与实现](../../_lab/batches/20261202-aab35e60dc/reviews/final-method.md) · [复现与反例](../../_lab/batches/20261202-aab35e60dc/reviews/final-replay.md)。初轮记录见 [V1 方法复核](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-method.md) · [V1 独立复算](../../_lab/batches/20261202-aab35e60dc/reviews/p02-replay.md) · [V1 文献与问题](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-sources.md)。

## 立项依据

[Squire & Trapp，Using Complex Variables to Estimate Derivatives of Real Functions](https://researchrepository.wvu.edu/faculty_publications/426/) · [Martins、Sturdza、Alonso，The Complex-Step Derivative Approximation](https://mdolab.engin.umich.edu/bibliography/Martins2003a.html) · [SciPy least_squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
