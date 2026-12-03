# P15 有限幂级数工坊 · 独立系统审查

评审人 `/root/review_systems`，批次 `20261202-4870ed28`，V1 提交 `5781478bd8069e9e9443bf4ad22f028f373effce`，项目树 `5babfc71cac3f6acef95844cf638e3b003610865`。在固定版本中从本目录执行 `python -B check.py`，CPython 3.12.14。[独立脚本](check.py) · [全部输入、系数和错误](raw.txt)

**核心通过。** 为 f=−3x/2+2x²/5−2x⁴+O(x¹¹) 使用 Lagrange 反演直接枚举负二项式各项，从 [tᵏ⁻¹](t/f(t))ᵏ/k 求出十个逆系数。结果逐项一致，包括第十阶 454157402243072/2270041927734375。CLI 的两个回代都给出 x。分别改动第七阶方程的五个字段和两个回代向量，七项均被拒收。其余运算分别用手算的低阶系数或等比数列核查，合法精度与非法常数项等三条错误路径可重现。

**证书与校验边界。** 将第一阶方程在同一 JSON 对象中依次写 `"known":"999"` 与 `"known":"0"`，`verify` 报通过。读取方会丢弃第一值，人工审阅与程序可取到不同文字。案例和证书均宜拒绝重复键。README 把 `reciprocal` 的输出称为乘积证书；把 `(2/3−x/5)⁻¹` 的自生成证书交给同一 `verify` 却以 2 退出。建议为乘法逆按原 f 与声明 g 逐阶核对 `f_times_g`、单位元与输出精度，并以损坏候选、损坏乘积和合法较低阶分别验收。

**参照。** FLINT 文档区分常数可逆的乘法逆与一次项可逆的复合逆，另给 Newton 等较高阶算法；Sage `revert` 的 2x+3x²−x⁴ 示例给出 1/2、−3/8、9/16、−131/128；OEIS A000108 的闭式检验二次反演的下标。这里的三角方程便于逐阶阅读，适用系数域是 ℚ。未量测与 FLINT 的大阶运算速度。OEIS 网页入口在本次工具中无法取回，已读取 OEIS 官方数据镜像的原始条目。[FLINT](https://flintlib.org/doc/fmpq_poly/index.html) · [Sage](https://doc.sagemath.org/html/en/reference/power_series/sage/rings/power_series_poly.html#sage.rings.power_series_poly.PowerSeries_poly.revert) · [OEIS 数据](https://raw.githubusercontent.com/oeis/oeisdata/main/seq/A000/A000108.seq)
