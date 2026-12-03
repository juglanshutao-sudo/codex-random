# 骨料仓的逐盘水量回算 · 交付与复验

按各仓检测的发布、生效和样龄还原投料时刻，再找出全盘第一次同时具备计量条件的时点。

在示例里追踪提交时间、同刻冲突和负水量，检查哪一盘能重新开秤。

[演示或可用原件](../evidence/recovery.json) · [验证材料](../examples/aci.json) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
node batchwater.cjs examples/overlap.json
```

示例中含受阻盘次，因此 CLI 会生成报告并返回状态码 3。改用 `examples/shift.json` 可运行全部就绪的班次。

复验命令为 `python3 verify.py`。依赖及可选工具见项目 README。

## 范围与评审

计算采用输入的配方与历史检测。真实试样代表性、秤和探头校准、现场投料票据均需另验。

[实用软件终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-practical.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/practical-v1.md)。

## 立项依据

ACI 的算例把实测骨料含水用于湿料称量和另加水换算。 [需求来源](https://www.concrete.org/Portals/0/Files/PDF/E1-16v3.pdf#page=16)

[ACI E1-16 §3.3.5.2, §3.3.6](https://www.concrete.org/Portals/0/Files/PDF/E1-16v3.pdf#page=16) · [WSDOT FOP AASHTO T255](https://www.wsdot.wa.gov/publications/manuals/fulltext/M46-01/t255.pdf#page=6) · [National Precast Concrete Association](https://precast.org/blog/aggregate-moisture-content-testing/)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
