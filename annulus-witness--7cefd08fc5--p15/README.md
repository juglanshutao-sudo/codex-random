# 圆度见证 · Annulus Witness

计量员给出一个截面的带编号探针点和允许的圆心矩形，程序求可包住全部点的最薄同心圆环。在要求的数值误差或分割预算内，输出连续圆心域上的全局宽度区间、一个可行圆心和该圆心上的内外接触点。适合在签发测量记录前，先复核有限点的几何计算。

## 生成与独立复核域覆盖证书

在本目录使用 Python 3.9+。第一条命令生成证书，第二条由接收方独立核验原始 CSV、圆心域及完整宽度区间。也可以直接核验随附的 evidence/v3-cover.json。

```sh
python3 -B annulus.py data/hemisphere_xy_um.csv --box -.02 .02 -.02 .02 --tol .00001 --unit um --certificate /tmp/annulus-cover.json
python3 -B check_cover.py data/hemisphere_xy_um.csv /tmp/annulus-cover.json --box -.02 .02 -.02 .02 --tol .00001 --unit um
python3 -B verify.py --output /tmp/annulus-grid
python3 -B verify_cover.py --output /tmp/annulus-certificate-check
```

半球算例的证书为 1159 字节。检查器读出 109 个完整覆盖叶，重新计算出宽度上下界，验证半径与接触点。成功输出 verified=true，证据缺失、边界值不符或输入被修改时返回码 2。接收方应自行指定委托的中心框、单位、容差，并使用原 CSV 字节。在无求解器环境中仅需复制 check_cover.py、CSV、证书。[证书示例](evidence/v3-cover.json) · [独立复核输出](evidence/v3-checked.json)

## 复现一次测算

进入本目录，用 Python 3.9 或更高版本运行。仅依赖标准库，计算无需联网。

```sh
python3 annulus.py data/hemisphere_xy_um.csv --box -.02 .02 -.02 .02 --tol .00001 --unit um --audit /tmp/annulus-radii.csv
python3 annulus.py data/paired_mm.csv --box .25 .75 0 0 --tol 0 --unit mm
python3 annulus.py data/hemisphere_xy_um.csv --box -.02 .02 -.02 .02 --tol .00001 --unit um --budget 0
python3 verify.py --output /tmp/annulus-verify
```

第一条命令测算一份由已发表实测剖面重建的 12 点截面。108 次分割后，最小宽度约在 0.01012543 至 0.01013491 µm，圆心为 (−0.00109130859375, 0.0001611328125) µm。H240、H120 分别决定该圆心的内外半径。固定原点给出约 0.011684 µm。若该**重建点集**的判据是宽度 ≤ 0.01014 µm，上界已经足够判定；若限值为 0.01013 µm，本次区间跨过限值，应收紧求解误差或保留未定。半球示例的区间宽度仅反映算法求解误差。第三条命令给出预算中止时的区间，约为 [0, 0.011684000001] µm（此处向外显示）。

第二条例子的横轴点位于 −5、−4、4、5 mm。允许 x∈[0.25,0.75] 且 y=0 时，宽度为 (5+x)−(4−x)=1+2x，最薄圆环出现在左边界，宽度 1.5 mm。中心框换为 [−0.5,0.5] 时宽度为 1 mm。改变圆心限制会改变报告结论。

## 自有点位与输出

CSV 编码为 UTF-8，恰含 id、x、y 三列。不同 ID 可以拥有相同坐标。所有坐标、四个框端点、--tol 与判据应使用同一长度单位。--box 顺序为 xmin xmax ymin ymax；闭区间允许退化为单点或一条线。--unit 标记数值所用单位。--tol 是非负绝对求解误差。--budget 限制拆分矩形次数，默认 50000。有效但未收敛的结果照常返回 JSON，读取 termination 判断。命令行和 CSV 错误退出码为 2。

- width_lower、width_upper 夹住域内最优值；width_upper 同时给出返回圆心的可行宽度上界。gap 是两者之差。每个长度以精确十进制字符串给出。
- inner_radius 和 outer_radius 各含两个数，向外夹住相应半径。inner_contacts 和 outer_contacts 列出当前圆心所有精确并列的点。逐点 CSV 给出半径区间和角色。
- tolerance 表示达标，budget 表示预算耗尽，arithmetic_resolution 表示剩余候选盒已达到整数刻度分割极限。后二者仍有有效区间。选中圆心可能不唯一。

## 下界的证明和算术

在任一闭矩形 B 中，对每个点 i，计算到矩形的最近距离 lᵢ（逐轴投影）和最远距离 hᵢ（逐轴选远端）。该框内每个圆心上的外径向距离至少为 max lᵢ，内径向距离至多为 min hᵢ，因此宽度至少为 max(0, max lᵢ − min hᵢ)。每个测试圆心给出可行上界 U。优先队列每次取下界最小的矩形沿长边二分，两个闭子矩形并集覆盖父框。子下界取自身与父下界的较大者。下界 ≥ U 的分支可丢弃，因为已有一个宽度 ≤ U 的可行点。不可再分叶的界单独保留，程序继续检查其他可分叶。全局下界取可行 U、队列下界与所有不可再分叶下界的最小值；空集合不参与比较。终止判断发生在任意一次完整拆分之后，预算到期不会漏掉尚未处理的半框。

十进制输入按共同小数位数再加 12 位保护位映射为任意精度整数刻度。坐标差、平方距离和判等都精确，整平方根向下取整，平方不等时加一得到向上取整。下界用“外向下 − 内向上”，上界用“外向上 − 内向下”。所有平方距相等可直接认定宽度为零。刻度只限制测试圆心和分割位置，各个矩形的下界仍覆盖连续实数域。非常紧的容差会触及刻度或预算。单个数支持最多 80 位十进制系数、十进制指数绝对值不超过 60。

## 数据用途和来源

- Reeve (1979) 图 7.2 的 hemisphere 列记录玻璃半球 L9474 经 12 次 30° 转位测量后的剖面估计。data/hemisphere_profile.csv 保留这 12 项公开数值（微英寸）；data/make_hits.py 按 1 微英寸 = 0.0254 µm，叠加**演示设定**的 10000 µm 基圆半径，以 30° 步进转为 x/y 并舍入到 12 位小数。本报告针对所得 CSV。原文报告各剖面估计标准差为 0.13 微英寸。本仓库没有原工件直角坐标或原工件基圆半径。命令 `python3 data/make_hits.py` 可重新生成输入。仅转录数值事实，未复制图表。[原始报告](https://emtoolbox.nist.gov/publications/nbsir79-1758.pdf)
- Mitutoyo 的仪器资料将 MZC 的径向间距与 LSC、MCC、MIC 区分开，并讨论偏心调校。软件采用 MZC 的径差并显式接收圆心约束，未实现测台校正或轮廓滤波。[Mitutoyo 测量参考](https://www2.mitutoyo.co.jp/eng/useful/E11003/pageindices/index64.html)
- NIST 讨论 CMM 点集的最小圆环非凸性，以及平方问题的线性规划近似。我们保留真实欧氏径差，使提前停止仍能回答误差范围；点数乘以访问矩形数决定主要耗时。[NIST 最优圆环](https://math.nist.gov/mcsd/Reports/96/yearly/node25.html)
- Smid 与 Janardan 给出了全平面最近与最远 Voronoi 图的表征及最优中心趋向无穷的情形。本工具接受用户指定的紧致中心框，包括边界；不从有限框外推全平面结论。[原论文](https://people.scs.carleton.ca/~michiel/roundness.pdf)
- 单迹圆度测量同时含主轴和工件偏差，精密校准可通过多次转位分离。CSV 求解不会恢复未测角度，也不会估计探针误差、校准不确定度或整件合格性。[NIST 测量方法](https://itl.nist.gov/div898/handbook/mpc/section3/mpc344.htm)

以上材料于 2026-12-02 查阅。其余数据为本项目自造的对称解析夹具或固定种子的测试点，程序独立编写。

## 阶段记录

[预设失败条件](stages/assumptions.md) · [V0 与 V1 记录](stages/progress.md) · [V2 提前终止修复](stages/v2.md) · [V3 域覆盖证书](stages/v3.md) · [实测重建算例输出](evidence/v1-hemisphere.json) · [测点审计](evidence/v1-radii.csv) · [随机网格原始结果](evidence/random-grid.csv)

[独立评审和终验记录](REVIEW.md)
