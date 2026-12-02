# P01 独立评审 · 研究问题、文献和误差解释

评审者 /root/literature，2026-12-02，批次 20261202-2c70a828。冻结提交 `e9fb6e1f2d34e2974ca418b4456342773139ae21`；从私有 Git 对象库逐文件提取该提交的项目树。在 Linux 6.18.64 x86_64、CPython 3.12.14、mpmath 1.3.0 环境下实测。未参加研发，未使用 Dot。

**V1 判定**　默认 270 格点支持 H1 和 H2，阈值、输入和驳回判据可以由公开数据独立计算。此结论成立于三个变换、登记时点、绝对误差与选定阶数。有限阶方法对晚期振荡的近似误差可在当前工作精度耗尽前主导总误差，本项目没有据此给出所有实轴反演的精度上限。此次未发现影响登记结论的工程错误。

## 已知方法与问题的贡献

AnaFlow 的 Stehfest 文档给出正实轴采样、偶数阶以及阶乘权重，其浮点实现说明提到高于 20 阶的不稳定性。mpmath 的方法文档也说明实轴节点对离轴极点的振荡信号有困难，且交替大系数可能引起精度损失。当前工作的价值在于将有限阶近似与实际算术偏离在一组完全指定的输入上分别测出；这些已知机理无需由有限网格重新证成。[AnaFlow 1.2.0](https://geostat-framework.readthedocs.io/projects/anaflow/en/stable/api/anaflow.tools.laplace.stehfest.html) · [mpmath 1.3.0](https://mpmath.org/doc/current/calculus/inverselaplace.html#gaver-stehfest-algorithm)

DLMF 1.14.21 的指数平移以及 1.14.23 的变换求导公式给出 `t exp(−t) ↔ 1/(s+1)²`。项目用解析值作真值，用 150 位算术重放同一有限公式估算舍入偏离，另以 de Hoog 法校验解析对照。高精度重放是数值参照，没有附带区间误差保证。条件因子度量的是具体加权和的相消，无法单独证明在哪个节点、乘除或累加环节损失了多少位。[NIST DLMF 1.14.21](https://dlmf.nist.gov/1.14.E21) · [NIST DLMF 1.14.23](https://dlmf.nist.gov/1.14.E23)

## 复验与留出点外部对照

```sh
p=/tmp/umber-p01-literature-v1
python -B laplace.py survey --out "$p/survey.json"
cmp evidence/survey.json "$p/survey.json"
python -B -m unittest -v
python -B checks/reference.py > "$p/reference.json"
cmp evidence/reference.json "$p/reference.json"
python -B "$p/check.py"
```

工作目录为 `/tmp/umber-p01-literature-v1/laplace-balance--2c70a828--p01`。两次 cmp 均返回 0，五项自测通过。直接从原始记录重新统计，H1 在校准集 12/12 条轨迹至少出现一次顺序双精度绝对误差上升；270 个点按同项 fsum 后有 152 次绝对误差减小、118 次增大。H1 要检验「至少一次」，不宜描述为每一次增阶都恶化。相同浮点项改变求和顺序对总误差符号的影响与有限阶近似误差可相互抵消。

另以 mpmath 的 100 位上下文，独立执行 `invertlaplace(lambda s:1/(s*s+1),t,method='dehoog',degree=90)` 和同库 40 阶 Stehfest。项目留出集只涉及三项时点，三个参考的角色分别是解析真值、复平面方法、同阶实轴方法。表中列出绝对差。

|t|60 位估计与解析值|60 位估计与 150 位重放|外部 de Hoog 与 sin(t)|外部同阶 Stehfest 与 150 位重放|
|---:|---:|---:|---:|---:|
|5.5|3.707145e−6|2.772931e−37|8.309648e−80|8.790697e−33|
|6.75|1.810333e−4|1.263397e−36|1.555961e−79|1.824333e−32|
|7.5|3.839854e−4|1.965939e−37|5.218707e−79|9.644654e−33|

H2 要求至少两点绝对误差大于 1e−6 且距高精度重放小于 1e−25，实际三点全部满足。H1 的校准集已用于可行性研究，协议对此有说明。H2 时点与外部参照脚本的 12 个校准点无重叠；工作树和单一冻结提交本身无法认证登记的墙钟时间。

## 外推压力检验

保持相同 sine 变换和 100 位运算，实际分别运行 `python -B laplace.py point sine 5.5 --order 40 --digits 100` 与 48 阶版本。绝对误差从 3.707145e−6 降至 2.133095e−7，越过 1e−6 的另一侧。t=6.75、7.5 的 48 阶误差仍为 1.957649e−6、2.410828e−5。因此 N=40 的三个留出点揭示在该阶数提高工作精度的限制，无法推导任意阶数都达不到该容差。此外，t=0.001、N=40 的 60 位正弦误差仅 2.433626e−22，t=32 则为 0.5581。报告面向绝对误差目标的读者最为准确；真值接近零时要解释“有效位”的相对含义，需要另一指标。

完整临时输入、命令脚本与输出见 `/tmp/umber-p01-literature-v1/check.py`、`check.txt`、`survey.json` 和 `reference.json`。原始冻结实验的数据与外部可执行基准也保存在项目 `evidence/` 和 `checks/reference.py`。
