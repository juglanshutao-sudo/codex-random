# P01 独立终验 · 研究问题、外部基准和适用范围

**结论：通过。** 冻结提交 `343e61f1954783c89dd299e9f27631d49aa77b11`。登记实验的 H1/H2、V2 对接近零的解析真值的修订、V3 标明来源的误差过零见证均经复算。V3 新增结果给出了依据时间和阶数选择结论的边界，未把挑选的见证放进原登记分母。

评审者 /root/literature，2026-12-03，批次 20261202-2c70a828，Dot 未参与。终验从私有对象库取指定提交的项目树，对每一文件重算 Git blob 摘要。环境为 Linux x86_64、CPython 3.12.14、mpmath 1.3.0。

## 实际复核

在该提交的项目目录运行以下命令，重新生成的三份 JSON 分别与提交中的 `evidence/survey.json`、`evidence/v3/oscillation.json` 和 `evidence/v3/external.json` 逐字节一致，10 项回归测试通过。

```sh
p=/tmp/umber-p01-literature-final
python -B laplace.py survey --out "$p/survey.json"
python -B oscillation.py --out "$p/oscillation.json"
python -B checks/oscillation_reference.py > "$p/external.json"
python -B -m unittest -q
```

独立从 270 个格点重算，12 条校准轨迹均有双精度增阶误差上升。fsum 胜出 152 次、恶化 118 次。N=40 的三个登记留出点，60 位绝对误差为 3.707145e−6、1.810333e−4、3.839854e−4，与同阶 150 位重放距离最大 1.264e−36。独立以 de Hoog 90 阶计算同三点，与解析正弦之差均小于 6e−79。点的集合来自固定设计。它们验证可重放的数值观察，无法估计随机变换获得某种精度的概率。

另以 720 位 mpmath 计算十进制 330 位 π 近似值的正弦，调用 V3 实际 CLI 的参考真值。程序采用 553 个工作位，与外部参考的相对差为 1.13e−151。两次舍入一致是经验判断，项目已说明其与严格区间证书的区别。

## 新结论的独立检验

用独立脚本对 41 个格点、三个阶数和所有过零括号端点直接调用 mpmath 的 Stehfest 实现，从 `估计值 − sin(t)` 重算阈值与符号。以下每个括号端点异号、宽度不大于 1e−12。

|阶数|41 点中绝对误差≤1e−6|已检出的过零括号中点|
|---:|---:|---|
|32|0|6.221045496286|
|40|0|6.496185387554|
|48|16|5.898754268992、6.869381577050|

连续的有限阶公式在每个异号区间至少有一个零点；搜索网格无法给出其他区间的零点个数。在有意挑选的 t=6.4961854 处，40、48 阶带符号误差依次为 +6.301141089e−12 和 +2.789842223e−6；在 t=5.5 则为 −3.707144981e−6 和 −2.133095227e−7。两对见证抵制向所有时点外推一种统一的增阶方向。解析变换、实轴反演与离轴极点的已知困难在项目中均有相应出处；这些实验不提供一般的误差上界。[mpmath 反演文档](https://mpmath.org/doc/current/calculus/inverselaplace.html#gaver-stehfest-algorithm) · [DLMF 变换求导](https://dlmf.nist.gov/1.14.E23)

长期复核可按 [V3 设计](../evidence/v3/design.md) 所列网格调用外部方法。此次独立脚本及输出在 `/tmp/umber-p01-literature-final/{check.py,check.txt,cross.py,cross.txt,near-zero.txt}`。研究结论仅适用于声明的模型、时点、阶数和损失；未发现影响该范围的重要差距。
