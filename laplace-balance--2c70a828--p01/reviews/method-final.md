# P01 · V3 独立方法终验

评审者 method，批次 20261202-2c70a828，Dot 未介入。冻结提交 `343e61f1954783c89dd299e9f27631d49aa77b11`。使用 `/tmp/umber-extract.py` 提取 27 个跟踪文件。CPython 3.12.14、Linux x86_64、mpmath 1.3.0。工作目录为 `/tmp/umber-p01-method-v3`。

**通过本项目声明范围内的方法终验。** 我在 V1 指出的总绝对误差字段和近零解析正弦精度问题均已修复。运行 `python3 -m unittest -q` 输出 `Ran 10 tests ... OK`。`python3 laplace.py survey --out rerun.json` 输出 `270 points | H1 True | H2 True`。从原始 270 行解析十进制为精确 Fraction，三种方法的总和与 summary 全部相等，依次约 3.176115591e9、3.036169844e9 和 17.36175818。使用 240 位独立双重求和核对全部同阶重放，最大绝对差为 7.1346424e−126。

以 `t=mp.nstr(mp.pi,d)` 作为 `point('sine',t,40,60)` 的输入，另用 750 位 mpmath 算解析正弦。d=140、180、210、300 时，相对误差分别为 1.567e−150、1.046e−151、2.614e−153、5.17e−151。V1 把 210 位输入的真值错报约 30 个数量级；同一输入现为 −4.3340666e−210，符合独立对照。

`python3 oscillation.py --out cross.json` 后 `cmp cross.json evidence/v3/oscillation.json` 退出 0。用外部 mpmath 的同阶 Stehfest 值减去解析正弦，独立检查每个登记区间的两端，4 个区间均实际异号。32、40、48 阶在 41 个时点上分别有 0、0、16 个百位结果满足 1e−6 阈值。此为给定函数、时点、阶数与精度的有限结果。未观测到的零点、其他变换与一般误差界仍超出证据。复算脚本见上述目录的 `independent.py`，冻结证据见 `evidence/v2`、`evidence/v3`。
