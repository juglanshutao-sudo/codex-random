# 摆顶余角 · 复现与反例评审

项目 20261201-8c7d55fa-P02，评审任务 `/root/research_reproduce`，2026-12-02 UTC。冻结提交 `651835e631111b36228ecdf9d647b9a7a0a34d45`，项目元数据版本 1.0-review。结论为通过，注册格点的两个数值判据均得到复现。

## 原始结果

将冻结树中 23 个文件的内容逐项与 Git blob SHA-1 比对后复制到隔离目录。Linux x86_64、glibc 2.41、CPython 3.12.14。重绘用 Matplotlib 3.10.8，独立特殊函数复核用 mpmath 1.3.0。在临时副本中运行下列命令。

```sh
python -B saddle.py case > case.txt
cmp case.txt evidence/demo.txt
python -B reproduce.py rerun
(cd rerun && sha256sum -c ../evidence/SHA256SUMS)
python -B -c "import figure; from pathlib import Path; figure.ROOT=Path('rerun'); figure.main()"
cmp rerun/period-and-stall.png evidence/period-and-stall.png
python -B -m unittest -v
```

全部 5 张 CSV、主 JSON、演示与图同冻结版逐字节相同，10 项测试通过。扫描共 126 条轨迹、252 个读数，3 条轨迹到时限仍未过底。主格点 δ=10⁻¹⁴、h=1/256 的 gap/Hermite 相对误差为 1.879285134897949×10⁻¹²，angle/Hermite 相对误差为 0.09637114206212435，后者为前者的 5.128074514746673×10¹⁰ 倍。冻结阈值分别为 ≤10⁻⁷ 和 ≥100 倍。主表 SHA-256 为 `e04eb00d4817e84473cd808026d0c17d03157f850e5dcbb077e8fbcb0f7e0bd6`。

## 用另一参考函数复查，并反转坐标比较

设 `mp.dps=90`，将输入 binary64 的 δ 精确转为 `mp.mpf`，计算 `4*mp.ellipk(mp.cos(mp.mpf(delta)/2)**2)`。主格点参考周期为 137.262531374385902。用此数和 CSV 内的两种 Hermite 周期重算，相对误差分别为 1.87927781053488×10⁻¹² 和 0.0963711420621243，阈值裁决一致。

独立选择 `delta=math.nextafter(math.pi,0)`，调用 `observations(delta,1/256,128)`。这次释放点接近最低处，数学周期约为 6.283185307179586477。常规坐标第一步便有位置更新，Hermite 相对误差约 1.939×10⁻¹²。余角坐标直到第 25,686 步才有位置更新，相对误差为 62.87584。两条轨迹最终都检测到过底。结果说明坐标选择的优势与释放点所在区域有关。这里的真值、输入和时限均属于无阻尼、无驱动理想摆的构造实验，未引入仪器或真实摆的测量误差。[预注册](../preregistration.md) · [原始网格](../evidence/sweep.csv) · [参考周期与轨迹实现](../physics.py)
