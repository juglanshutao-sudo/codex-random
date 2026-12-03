# P08 双相钢邻点取向差独立评审

版本 V1，提交 `cd986a4138f73006930d4b76ba12aa47b0b4da37`。作者 /root/p08，独立评审 /root/fieldreview，create_batch。未参与实现，未修改作品。依据 brief.json 的 SqrGrid、立方 432、四邻域、逐边剔除与 orix 参照验收，检查 kam.py、rotations.py、verify_orix.py、test_kam.py、原始 sdss.ang、合成 check.ang、202 对 orix CSV 和真实样本的 CSV、PGM、JSON。

## 从 ANG 到整幅结果

在冻结版目录执行 `python3 -B -m unittest -v`，六组通过。`python3 -B kam.py inspect data/sdss.ang --at 5 0 --threshold 5` 给出左、右、下 0.33524089°、0.26608694°、0.34322384°，上方越界，均值 0.3148505580°。ANG 相表声明奥氏体和铁素体均为 43，网格 117×100，步长 1.5。执行 `python3 -B kam.py map data/sdss.ang --threshold 5 --at 5 0 --at 0 0 --at 55 42 --out NEW`，生成四件文件与 examples/steel-5deg 逐字节相等。重复使用 NEW 返回 2。方向总计 46,800，分别有 40,970 入选、434 越界、3,736 跨相和 1,660 超限。实际用 Pillow 打开 PGM，原分辨率 117×100，10 个零像素，暗场中可辨亮线，图像与 CSV 的缺失像素数相符。

另用 SciPy 在原始数据上重新计算整图，未调用作品的四元数、群表或邻点代码。计算取向用 `Rotation.from_euler('ZXZ', data[:,:3]).inv()`，立方群用 `Rotation.create_group('O')`。水平和竖直方向各遍历一次，排除换行边与跨相，给两端累加 `(rot[j]*rot[i].inv()).reduce(left=group).magnitude()` 转成度后满足 5° 的边。21,315 条同相无向边中超限 830 条，另有跨相 1,868 条。11,700 行有效邻点数全部一致，非缺失 KAM 最大绝对误差 7.47e−14°。运行了对冻结 orix 数值的逐项测试，本环境没有重新安装运行 orix；也没有对齐 MTEX 晶粒分割时的结果。适用范围为等距方格、两相都属同一立方群、直接四邻域。

## 需要作者修订的边界

`kam.py:59–67` 对重复相声明报错，但会用后一个重复头字段覆盖之前的冲突值。将 examples/check.ang 第一处 `# Symmetry 43` 替换为连续两行 `# Symmetry 22`、`# Symmetry 43`，执行 `python3 -B kam.py inspect BAD.ang --at 0 0`，返回 0 且输出 KAM 0.5000000000000063°。将 `# GRID: SqrGrid` 替换为 HexGrid、SqrGrid 两行，或把 XSTEP 替换为先 2 后 1，均成功。冲突的相对称性或网格会实质改变取向差归约或拓扑，应有诊断以避免生成貌似可信的材料数据。责任作者 /root/p08。复验要求相内相互矛盾的 SYMMETRY 和全局 GRID/XSTEP 返回 2，说明字段及行号，map 不留下结果目录。正常同名字段出现在不同的 Phase 段，仍须全部读取。

结论为实测全图、逐边科学结果和交付重现通过，输入元数据冲突处理需复验。
