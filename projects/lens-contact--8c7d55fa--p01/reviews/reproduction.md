# 擦边透光 · 复现与反例评审

项目 20261201-8c7d55fa-P01，评审任务 `/root/research_reproduce`，2026-12-02 UTC。核查版本 `651835e631111b36228ecdf9d647b9a7a0a34d45`，项目元数据版本 V3-author。结论为通过，适用范围为预注册的几何网格及其 binary64 结果。

## 隔离复算

依据 `git ls-tree -r` 的 16 个 blob，将逐文件比对 Git blob SHA-1 的内容复制到临时目录。系统为 Linux x86_64、glibc 2.41、CPython 3.12.14、mpmath 1.3.0、Matplotlib 3.10.8。以下命令在该副本中执行。

```sh
mv results frozen
python -B study.py case --ratio 1/2 --k 44 > case.json
cmp case.json evidence/v1-case.json
python -B study.py run
python -B study.py sensitivity
python -B plot.py
diff -rq frozen results
python -B -m unittest -v
```

单例、252 行主表、39 行敏感性表、汇总及诊断 PNG 与提交逐字节相同。主表 SHA-256 为 `a4fcae49aab006c7ef94f2702a869f3b595d7630523d821f0bc6881b07c338c6`。9 项测试通过。图形渲染时 Fontconfig 提示系统字体缓存目录不可写，图像仍与冻结文件相同。

## 独立读数及边界

另以 mpmath 150 位精度直接求两个扇形减风筝的封闭式，读取 `distance_hex` 得到精确的已舍入中心距。对尺度 0 的 84 个形状，74 个面积大于零，10 个已折叠为外切。74 项与表中 32 位有效数字的弦积分参照相比，最大相对差为 3.83×10⁻³² 以下。只保留 k≥24 且参照为正的 41 项，重算得到 series 最坏相对误差 7.09217457766319×10⁻¹⁶，acos 和 series 的误差中位数之比为 1.9454708815602196×10¹⁹，分别满足 10⁻¹⁰ 和 1,000 倍判据。

另取 R=1、binary64 r=0.3，`d=math.nextafter(1+r,0,steps=20)`，十六进制值为 `0x1.4ccccccccccb9p+0`。150 位参考面积为 2.63059308284×10⁻²²，series 的相对误差约 5.51×10⁻¹⁶。这个额外样本检验了非预设半径比。将 R 改为 2⁻⁵⁴⁰、r=R/2、d=1.25R，数学面积约为 1.00824×10⁻³²⁶，三个输入均可表示，series 的输出为 0。已舍入距离保有穿入深度时，最终面积仍可能超出 binary64 的表示范围。输入均由公式合成；这些结果不产生任意尺度的精度保证或观测误差估计。[预注册](../preregistration.md) · [运算与弦积分](../lens.py) · [逐形状读数](../results/sweep.csv)
