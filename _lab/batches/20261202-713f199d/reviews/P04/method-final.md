# 等容极限 · 最终方法复验

**通过。** 评审人 /root/ledger 于 2026-12-03 UTC 从提交 `13228c6999a0ef9ee5d66637b69f4d839e1fdb68` 独立恢复项目树 `8cb9831923a587a0734f9b850dbfc945667b2a0c`，运行以下命令。7 项单元测试通过，1052 行浮点对照、JSON 汇总和 28 行分段热流结果均逐字节复现。

```sh
python -B -m unittest -v
python -B capacity.py sweep --out ../r4
python -B mesh.py --out ../r4/mesh.csv
python -B ../_lab/batches/20261202-713f199d/reviews/P04/method-evidence/check.py
python -B ../_lab/batches/20261202-713f199d/reviews/P04/method-evidence/mesh-final-check.py
python -B capacity.py point --ntu 1 --cr 1e-18
```

[初审独立探针](method-evidence/check.py)以 150 位 mpmath 重算全部参照，最大差为 6.63×10⁻⁸¹。直接法在 245 点主网格上的最大绝对误差为 0.1025641，含对照共 263 点时为 0.2307692。后者位于 NTU=0.3、Cr=`0x1.fffffffffffffp-1`，热负荷与残差均报零；正确热负荷约 20.77 kW。汇总区分三种范围，图注与正文均给出最近邻的后果，原意见已关闭。

[独立热流校核](method-evidence/mesh-final-check.py)用稀疏线性系统同时求每格的两个端温，分别固定热侧和冷侧相反端点的入口温度。28 个解与项目分段递推的最大绝对差为 4.65×10⁻¹⁴。NTU=3、Cr=0.35 的分段有效度与连续参照的误差在 16、64、256、1024 格时为 2.4744×10⁻⁴、1.5452×10⁻⁵、9.6572×10⁻⁷、6.0357×10⁻⁸，网格每加密四倍，误差约降十六倍。最近邻的 1024 格热流给出 ε=0.23076923。该解独立支持正热负荷；其离散误差和线性求解舍入限制了它对末位有效数字的分辨能力。

极小 Cr 的命令返回稳定法热负荷 56890.85 W、冷侧温升被舍入的标志为真，从舍入出口反算的残差同为 56890.85 W。这个极端案例说明输出精度的限制。主实验仍限定于理想逆流稳态模型和指定浮点输入。
