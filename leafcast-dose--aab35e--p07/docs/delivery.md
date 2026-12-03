# 补纸槽的浆量单 · 交付与复验

用试片换算各叶所需浆量，在同一坐标框内标记纸张轮廓和缺损掩模重叠的位置。

先检查超框或重叠的草稿，再用摆正的两叶工单核对 8 mL 和 12 mL。

[演示或可用原件](../evidence/teaching-1to1.pdf) · [验证材料](../evidence/v3-cli.txt) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
node leafcast.cjs inspect examples/overlap.json --format json
```

复验命令为 `python3 verify.py`。依赖及可选工具见项目 README。

## 范围与评审

已核数字样张尺寸和掩模。实体打印、干料称重与试铸仍须由修复师在现场验证。

[实用软件终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-practical.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/practical-v1.md)。

## 立项依据

Folger 的补纸实务记录展示了用已知面积的取景框计量一槽多页缺损的过程。 [需求来源](https://cool.culturalheritage.org/coolaic/sg/bpg/annual/v05/bp05-08.html)

[Folger Shakespeare Library 实务](https://cool.culturalheritage.org/coolaic/sg/bpg/annual/v05/bp05-08.html) · [Futernick, Leaf Casting on the Suction Table §4.3](https://cool.culturalheritage.org/jaic/articles/jaic22-02-004.html) · [AIC Paper Conservation Catalog §26.4.6B](https://cool.culturalheritage.org/coolaic/sg/bpg/pcc/26_filling-losses.pdf#page=14)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
