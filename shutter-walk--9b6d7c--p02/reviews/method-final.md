# P02 方法与实现独立终验

批次 `create_batch 20261202-9b6d7c`，非 Dot；复验人 `/root/review_method`。冻结提交 `e761d4ac22549651ac87c1efd7030c8474753537`，项目子树 `8b42c210470b4d40379246308d098352a28c9769`。Linux x86_64 6.18.64，Python 3.12.14。以 `git ls-tree -r e761d4ac -- shutter-walk--9b6d7c--p02` 对每个文件核对 `git hash-object` 后复制到独立临时目录，以下命令从该副本执行。

## 两项原问题

分别执行前次报告中的两个 run 命令（新目录 signed 和 dominant），解压 signed/tracks.csv.gz。种子标签 −2、−1、0、1、2 得到五个不同的 (one,cve) 对；按每行标签和同一相机逐个重跑，五项均逐值相同。旧计划 12 条件重跑后，tracks.csv.gz 与 V1 冻结原件逐字节一致。在 D=10⁻¹⁵、Δt=τ=1、σ=10⁸、三帧的例子中，summary 的解析差为 −40，等于直接计算的 −4D[D+(σ²−Dτ/3)/Δt]。旧版报告 0。两项已关闭。

```sh
python -B -m unittest -q
python -B shutter_walk.py run --seed -2 --replicates 5 --out signed
python -B shutter_walk.py run --diffusion 1e-15 --interval 1 --exposure 1 --sigma 1e8 --frames 3 --replicates 2 --out dominant
python -B shutter_walk.py study --plan examples/study.csv --out repeat1
cmp repeat1/tracks.csv.gz evidence/v1/study/tracks.csv.gz
python -B shutter_walk.py study --plan examples/full-exposure.csv --out repeat3
diff -rq repeat3 evidence/v3/full-exposure
```

全套 12 项测试通过。满曝光补测的六个文件与归档逐字节相同。逐条件读取 7×1024 条轨迹，重新计算 g=(one−1)²−(cve−1)²、均值、样本标准误及均值 ±1.96 SE。它们与四列摘要的最大差为 1.11×10⁻¹⁶。每个估计器使用同一轨迹配对，全部七行保持 D=Δt=τ=1，短、长轨与噪声条件在表中明确列出。

## 有限增量 Fisher 信息

使用 NumPy 在 m=帧数−1 的原始增量坐标独立求解。令 E 为单位阵、J 只在上下第一条副对角线上为 1，设 A=2(Δt−τ/3)E+(τ/3)J，B=2E−J，K=DA+σ²B。分别解 K·U=A、K·V=B；信息矩阵为 tr(UU)/2、tr(UV)/2、tr(VV)/2。已知 σ 的界为 1/√I₁₁，两参数内部情形的界为 √(I⁻¹)₁₁。用此法比较七行已知界与五行未知界，绝对差均小于 10⁻¹¹。剩余两行 σ=0 处于方差非负边界，留空符合已声明的范围。

65 帧、σ=1 的两界为 0.313890 和 0.359228，CVE 解析标准差与后者之比为 1.085517。交点附近行的精确风险差为 −0.00058855，而模拟区间约为 [+0.00304,+0.02632]；输出正确保留了这次误判。该补测展示具体情况下区间可能失准，尚未衡量置信区间长期覆盖率。限于零漂移矩形快门和高斯增量的合成模型。结论通过。
