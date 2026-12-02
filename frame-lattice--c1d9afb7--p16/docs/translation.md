# 将桁架平移到很远处

两根共线杆连接 a=(T,0)、b=(T+1,1)、c=(T+2,2)。两端固定，b 受竖向 −1 N 载荷。在 T=2⁵³ 时，双精度浮点数不能区分 T 和 T+1。此前程序先转换三个绝对坐标再相减，将一条 45° 杆误算成竖杆，甚至返回 b 位移 (0.025,−0.05) m。正确的一阶位移模态为 (−1,1)，沿两根杆的伸长均为零。[旧输出](../evidence/translation/before.json) · [新输出](../evidence/translation/after.json) · [输入文件](../examples/translated_line.json)

现在先减**每根杆自己的两个原始端点**，再把有理数坐标差换算成米，最后转换成双精度杆向量。此操作独立于全局原点，对相距很远的连通分量也有效。首节点到各载荷点的力臂按同一顺序计算。若两个力臂在双精度下相减已经破坏杆的局部坐标差，则保留有理力臂，将报告的二进制浮点外力按其准确值参与矩运算，最后只将总矩转为浮点。此时很小的力残差乘上巨大力臂也会贡献可见的总矩残差；可结合 `force_residual_N` 检查。

## 验证

| 算例 | 对照 | 结果 |
|---|---|---|
| 共线两杆，m 和 mm 两种等价输入 | T=0、2⁵⁰、2⁵³、10¹⁰⁰ m | 八次均报告秩 1 和一项机制 |
| c 改为 (T+2,0) 的稳定 V 形，同样两种单位与四种平移 | 各单位制内与 T=0 完整工况对比 | 位移、杆力、反力、能量和力矩均一致 |
| A=(0,0)、B=(9,0)、C=(4,7) 的三角形再加原点附近独立杆，C 受 (180,−450) N | 三角形移至 (+2⁵⁴,−2⁵⁴) 和 (+2⁷⁰,−2⁷⁰) m | AB 保持 242.857142857 N，全部三杆杆力与三点的位移、反力逐值相同；全局力矩另用精确力臂对照 |
| 端点跨度 10³⁶⁰ m | 检查报告和退出状态 | 返回 `coordinate_range`、状态 2 |

从命令行读取模型时会保留原始十进制或整数输入；Python 调用方若先用 float 生成了已经舍入的坐标，则只能分析传入的值。坐标精确表示预算和 SI 长度的双精度范围各自受限。超出精确表示预算、跨度或杆长超过浮点上界，均返回 `coordinate_range`。非零局部分量低于浮点下界时返回 `coordinate_resolution`。

```sh
python lattice.py examples/translated_line.json
python -m unittest discover -s tests -p test_translation.py -v
python -m unittest discover -s tests -v
sha256sum -c evidence/translation/SHA256SUMS
```

[19 行平移原始结果](../evidence/translation/offset-grid.jsonl) · [全部 23 项测试](../evidence/translation/tests.txt) · [V1、V3 五份原件的逐字节回放](../evidence/translation/replay.json)
