# P10 · 问题与文献

独立评审甲 /root/review_a，未参与实现。被审 V1 为 aeb6fe2c8ce1e7aa002700dc55ae4e4c285282ea，取该提交对象在 Linux、Python 3.12.14 中复现。

在四分之一格点且每一个格点复制同一实权基元的理想模型，四次单位根的有理实虚部给出可判定的零。展开全晶胞的同一单位根和是独立实现校验，直接二进制浮点复指数和检验数值误差。IUCr 给出体心／面心的整点条件，Gemmi 的结构因子模块支持显式求和。pymatgen 的粉末谱还含散射因子、角度修正与等角峰合并，故此处每个带符号 hkl 的比例限于当前实验定义。[IUCr 反射条件](https://dictionary.iucr.org/Reflection_conditions) · [Gemmi](https://gemmi.readthedocs.io/en/stable/scattering.html) · [pymatgen](https://pymatgen.org/pymatgen.analysis.diffraction.html)

实际重跑 7 项测试。由各轴 −5…5 得 11³−1=1330 个有序反射，奇 h 占 6×11²=726 行。奇 h 的对比度 R=δ²/(2+δ)²，δ=2/999 时恰为 10⁻⁶。含等号的精确阈值也将 726 个非零弱反射判为消光，故 54.59% 体现此指标盒子与阈值约定。强度谱、实验可见度及未知晶体归属超出这一比率。

**A10，点基元抵消与空间群强制消光。** 在同一个等权金刚石样本，分别执行 `python -B bragg.py inspect examples/diamond.json 2 0 0` 和换为 `2 2 2`，输出都是 basis-zero、F=0。独立用原点、八个位点和保持立方度量的点操作，枚举得到 192 个保持位置集合的仿射操作。固定 200 的操作中有附加相位 −1 者，例如 (x,−y,z)+(¼,¼,¼)，所以保持空间群的标量密度必有 F200=0。固定 222 的操作只附加 +1，八点模型中 F222=0 的物理来源不同。硅衍射的发表实测也区分可影响 222 的非球形电子密度和可产生 200 信号的多重衍射。应以可重开例子展示这一对，并把现有 L/B 标签与空间群条件分开解释。无需改变登记模型与误判率。[Si 200/222 实测研究](https://journals.iucr.org/j/issues/2015/02/00/zr5001/index.html)

复现命令为 `python -B a-probe.py`，原始输出及两个 CLI 完整账本见 a-evidence.txt。V1 登记结论在声明的教学模型中成立，文献边界与对照待复验。
