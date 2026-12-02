# 等周期的两个陷阱 · V1 独立评审

评审者为本批独立审查员 literature，负责问题、已有工作、理论前提、证伪条件与图的盲读。审查提交 `54f14ed1560ef9c11c870aaceecfc6b8ae6b4340`。Linux x86_64，Python 3.12.14。从提交用 `git cat-file blob <提交>:<路径>` 取文件至临时目录。盲读图与冻结样本的 Git blob 同为 `5cb634cb32e533458dd50ed41ebe5252b0606022`。

**图的初读。** 未开 README 时查看 `demo/curve.png`。一条水平线与均匀杆曲线相交四次。图明确给出 B–D 和 A–C 两种可用配对，B–C 跨侧但镜像，误差约 −35%。只有“内外两支”的图注容易让读者把同侧的 A–B 算作可用。建议写成“分居质心两侧，一内一外”。图展示的周期高于最小值，不能据此判断相切时的处理。

**出处和推算。** MIT 的小振幅物理摆方程和平行轴定理给出 ℓ=h+k²/h。Wisconsin MC-8 明分等距与积为 k² 两种可能，并处理两刃周期略有差异的情形。Amrita 的步骤用十次振荡、四交点 AC/BD，还单独用相切处 EF=2k 测 g。本文均匀杆的 k=L/√12 已知，因此相切处虽仅有一个正半径，异侧两孔的间距仍给出有效 g。作品贡献在于把镜像陷阱、有限孔距和计时引起的失根同时量化。[MIT](https://ocw.mit.edu/courses/16-07-dynamics-fall-2009/c0c881f96f4ff4e21f082c88e8b015d6_MIT16_07F09_Lec24.pdf) · [Amrita](https://am-amrt.vlabs.ac.in/exp/compound-pendulum-symmetric/procedure.html) · [Wisconsin MC-8](https://pages.physics.wisc.edu/instructional/phys109/yoshi/physlab/manual/node16_ct.html)

**实际命令。** 从冻结快照运行 `python -B lab.py pair -0.2 0.2`、`python -B lab.py pair -0.2 0.4166666666666667`，周期均为 1.5755956293 s，所得 g 分别为 6.36107027 和 9.80665 m/s²。`python -B lab.py demo --out /tmp/lit41/p02-demo` 复现近组合根附近 194/1000 次无实根、有效组根误差 3.97337 mm；远组 0/1000 次、0.48893 mm。`python -B verify.py` 的 5 项通过。近组根误差仅以有解试次为分母，这个条件在 README 中交代清楚。

**需修正的功能差异。** 我另外运行 `python -B lab.py pair -0.2886751345948129 0.2886751345948129`，程序报告 double，g=9.80665。把这对孔当作两个单周期观测，输入以下精确 CSV，再跑 `python -B lab.py analyze /tmp/lit41/p02-double.csv --period 1.5245413805321204`。

```csv
x_m,cycles,elapsed_s
-0.2886751345948129,1,1.5245413805321204
0.2886751345948129,1,1.5245413805321204
```

程序识别到两个交点，却返回 `no_identifiable_pair`，配对为空。位置在 `pivots.py` 的 `analyze`，它建立 double 组后只遍历 inner/outer。输入没有超出均匀杆模型，且正好命中前述教学材料的 EF 例，使用者会错过一个可辨的 g。建议两侧均唯一地落在 ±k 时报告一组相切配对，并保留只有一种半径时全孔自由截距拟合不可辨的诊断。下一阶段可再以有限角振幅或计时系统偏移检验失根率有多依赖误差对称性。本轮未上实体刀口，也未评定真实振幅和计时偏差。
