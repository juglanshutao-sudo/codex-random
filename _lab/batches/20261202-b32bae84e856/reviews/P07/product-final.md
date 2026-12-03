# P07 · V3 终审

**独立通过。** 论文原件在全文件入口能区分 12 个结构与出版信息。相关性分析保留其他参数的假设，给出单一配对可达到的范围。一次独立的斜晶胞核算、实际删除字段和改变印刷精度，均得到可解释的相应变化。

2026-12-03，由 V1 非作者评审者以 `git archive d369c71cb182d9a6fbe5cf4cda8698f04cdb96c4:cell-volume-desk--b32bae--p07` 导出到新临时目录。项目树 `6a35d86663b5217ce84f9902fb0e99aca1663d99`，运行环境为 Python 3.12.14，外部核算使用 Gemmi 0.7.3、NumPy 2.3.5。`python3 -B -m unittest discover -s tests -v` 通过 19 项。

## 全文件成功、坏结构定位与修订重开

复用上轮论文完整 CIF（12,052,612 字节，SHA-256 `e2b329ee9cad395888c3d44ab98a30cbae25306f1d82c12c82d4d0f3093147cf`）。本机路径为 /tmp/p07-jx3083.cif。[论文公开数据附件](https://doi.org/10.1107/S2053229624004534/jx3083sup1.cif)

```sh
python3 -B desk.py review /tmp/p07-jx3083.cif --json > all.json
python3 -B desk.py review /tmp/p07-jx3083.cif --block nonexistent
python3 -B desk.py correct examples/transcription.cif --block compound_2 --set 'volume=1267.74(10)' --out revision
python3 -B desk.py review revision/corrected.cif --block compound_2 --json | cmp - revision/after.json
```

全文件现在退出 0，统计为 12 个 calculated、1 个 publication_metadata。明示不存在的块退出 2。将原件第 40024 行 `_cell_angle_gamma     83.412(6)` 单独删除后，重新运行全文件命令，退出 1，得到 11 个 calculated、1 个 incomplete（compound_3，`缺少名义参数：gamma`）和 1 个 publication_metadata。修订练习成功，重开 after.json 逐字节一致。

## 真实结构的条件可行域

```sh
python3 -B desk.py review /tmp/p07-jx3083.cif --block compound_3 --vary a gamma --json > real3.json
python3 -B desk.py review examples/coupled.cif --block cube --model examples/coupled.json --vary a b --json
PYTHONPATH=/tmp/p07-gemmi python3 -B tests/pair_oracle.py
```

独立选择论文 compound_3 的 (a, γ)，其六参原文为 `9.7711(8), 10.1924(6), 12.5863(7), 73.615(5), 79.528(6), 83.412(6)`，申报体积为 `1179.86(15)`。保持其他相关系数为零时，可行 ρ 为 [−1, 1]，工具给出 u(V) 为 [0.13456790977943436, 0.14664716457312824] Å³。要求精确等于印刷值 0.15 时需要 ρ=1.5856035418701926，超出可行域；若按显示末位舍入，ρ ∈ [0.7171566268179129, 1] 可以印成 0.15。

独立核算直接从原件读六个边际 s.u.，分别以 1e−5 Å 或 1e−5 度作对称扰动，用两次 Gemmi.UnitCell 的体积差分求导。对每轴令 w 为其导数乘以相应 s.u.，在 ρ=−1、1 分别求 `sqrt(w·w + 2ρ w[a] w[γ])`。所得端点为 0.13456790979384559 和 0.14664716458439936 Å³，最大偏差 1.4411×10⁻¹¹ Å³。另运行项目的特征值／Gemmi 基准，三个原配场景的 u(V) 端点最大误差为 1.3543×10⁻¹⁰ Å³。[Gemmi UnitCell](https://gemmi.readthedocs.io/en/latest/cell.html#unit-cell)

**能改变结论的边界。** 三条 10.00(2) Å 边、固定直角，背景取 ρ(a,c)=ρ(b,c)=0.8。独立由三阶相关矩阵行列式非负得到 ρ(a,b) ∈ [0.28, 1]，对应 u(V) ∈ [5.2, 5.727128425310541] Å³。原示例 `1000(5)` 不能精确匹配 5，但在整数舍入下兼容 [0.28, 0.68125]；只改 CIF 词元为 `1000.0(50)`，保持数值及物理模型相同，舍入容差收窄后兼容区间变为 null。工具在两次运行中仍给出同一可行物理区间，正确区分了印刷精度与结构约束。

本轮验证一阶局部传播、已给边际 s.u. 和单配对变化下的条件判断。原始精修协方差无法由一项体积不确定度确定；这些区间不构成对作者真实相关系数或完整 checkCIF 结果的测量。
