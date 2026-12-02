# P01 · V3 文献与结论终审

独立评审 P09。通过。初审要求报告近乎平局时的离散程度和短时测量开销。现有 V2 记录中，n=512、R=0、打散组的三个比值为 1.10090、1.03931、0.99221，README 明确给出范围及中位数；校准表保留空操作和空串调用。V3 表内四个相邻中位数变号区间与 summary.json 逐项一致。六块轮换和 5% 容差在补充方案中有定义。原协议 H2/H3 仍记拒绝。结论限制到本机、具体实现、有限种子和规定的词元频数分布。

Hunt–Szymanski 的相等位置对与 Allison–Dix 的位串计算界支持两类基线；文中未把本机交叉点归于原论文。已核对 sources、补充实现与保存的数据摘要，本轮无新增计时。[稀疏法](https://doi.org/10.1145/359581.359603) · [位串法](https://allisons.org/ll/Publications/1986IPL/)

## 本次核查的 SHA-256

```text
ddc57aa259a1a1ecb37b811fcdab46c774842d0f5602661ade0426b450fd798b  README.md
b26fa710ae319c751e29ea5680640a949b4e4b0b117f64521133c1609f5d6f75  REFERENCES.md
b442db3faef433afc95029ef2a678a2773083cabe77d118541c6c1abb36369dd  SUPPLEMENT.md
212ba3fd0e4ca04d6c67a5d3661d38fec8acdf624f4e3b0526c6b38439ad25b1  supplemental.py
960b403d94d4965158d3ea2d1b2ad6541815e47b81241eeac3f7e9d88c9581ef  evidence/v2/summary.json
11c502c4fddc66c08c271b236497e4d3273652e9db1aa6205636dd51a8677e0a  evidence/v3/summary.json
```
