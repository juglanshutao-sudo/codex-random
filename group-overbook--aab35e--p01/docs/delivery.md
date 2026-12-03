# 同团到场与订位上限 · 交付与复验

把具有同样个体到场率和两两相关的两种团体模型放到同一张损失表，比较各自接多少人。

打开终端给出的工作表，切换团体机制，检查 43 人与 44 人的交叉损失。

[演示或可用原件](../evidence/v3/same-moments.png) · [验证材料](../data/family-cross.csv) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。 浏览器打开终端给出的本地地址。

```sh
python3 booking.py serve
```

复验命令为 `python3 verify.py --reference`。依赖及可选工具见项目 README。

## 范围与评审

比较限于设定的团体生成过程、成本和订位规则。现场到场率与同团关系需另行估计。

[问题与已有工作](../../_lab/batches/20261202-aab35e60dc/reviews/final-sources.md) · [方法与实现](../../_lab/batches/20261202-aab35e60dc/reviews/final-method.md) · [复现与反例](../../_lab/batches/20261202-aab35e60dc/reviews/final-replay.md)。初轮记录见 [V1 方法复核](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-method.md) · [V1 独立复算](../../_lab/batches/20261202-aab35e60dc/reviews/p01-replay.md) · [V1 文献与问题](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-sources.md)。

## 立项依据

[Coughlan，Airline Overbooking in the Multi-Class Case](https://mural.maynoothuniversity.ie/id/eprint/6586/1/JC-Airline-Overbooking.pdf) · [SciPy betabinom](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.betabinom.html) · [GAO-20-191](https://www.gao.gov/assets/gao-20-191.pdf)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
