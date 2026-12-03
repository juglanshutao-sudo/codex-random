# 实验与迭代

## V0 · 两岸半区是否守恒

假设在 0、2、6、10 m 的非等距断面，岸端宽度若各保留半段，则分区覆盖 10 m，内点宽为 3、4 m。以两点测速替换等均值单点后总量不变，改为反向流速后负贡献应抵消正贡献。独立程序用有理数直接构造中点，没有调用主程序。

```sh
python3 experiments/v0.py
```

输入为 examples 下的 acceptance、paired、reverse 三个 CSV。实际运行保留在 [v0.txt](evidence/v0.txt)，净流量分别为 8、8、−4 m³/s，面积均为 10 m²。本轮只检验积分规则，正式校验和导出留到 V1。

## V1 · 转录至可回查的断面结果

实现严格 SI 表头、岸标、正深内点、单双点互斥、位置顺序、重复号和非自然断面校验。通过临时目录准备两份结果并一并发布。既可从左岸也可从右岸起测，摘要给出逆流抵消和最大绝对贡献行。

```sh
python3 examples/convert_sheet.py > examples/red_creek_si.csv
python3 gauging.py --profile natural examples/red_creek_si.csv demo/red-creek
python3 gauging.py --profile natural examples/paired.csv demo/paired
python3 gauging.py --profile natural examples/reverse.csv demo/reverse
python3 -B -m unittest -v
```

上述为初次生成示例的命令，已有结果可运行 `sh evidence/reproduce.sh` 在新目录回放。完整记录见 [v1-replay.txt](evidence/v1-replay.txt)。7 个测试方法通过，含多个非法输入子例。实务核算的净值和原纸表相差约 0.198%，在 [来源说明](SOURCES.md) 中列出中间舍入的逐行例子。本轮未闭项为独立评审、评审后修订与再验证。
