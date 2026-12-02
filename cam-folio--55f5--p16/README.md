# Cam Folio · 盘形凸轮运动核算

<!-- batch-55f5-release -->
**V3 已验收。** 36 套完整周期、22,272 行与 4,644 对镜像点可复现；粗采样漏掉的 56.6477° 峰值触发报警。[已复验源码 fee6a29](https://github.com/juglanshutao-sudo/codex-random/tree/fee6a29c42d4bafedbada4707c2458e4f5484051/cam-folio--55f5--p16) · [replica 审查](../_lab/batches/20261201-55f5acddbf/reviews/P16-replica.md) · [scholar 审查](../_lab/batches/20261201-55f5acddbf/reviews/P16-scholar.md) · [systemsqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P16-systemsqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

把一次旋转写成升程、停歇和回程表，得到滚子中心轨迹、凸轮工作轮廓和逐角度的接触诊断。适合机构学课程中编辑运动规律、检验设计假设，以及把同一组点送入绘图或数值软件。Python 3.9+，主程序和数值实验仅使用标准库。

```sh
python3 -B camfolio.py examples/index-wheel.json --out build/index-wheel
python3 -B camfolio.py examples/short-stroke.json --out build/short-stroke --step 0.25 --fail-on-risk
```

第二个例子刻意采用急升程，产生诊断并返回 3。正常完成返回 0，输入或路径错误返回 2。每次提供新的输出目录以保留之前的计算。首个例子在 0.5° 网格上得到 26.479° 的最大绝对压力角，最小局部偏置系数为 0.83069。

| 输出 | 怎样使用 |
| --- | --- |
| `samples.csv` | 按角度导入表格。位移、三阶角导数、速度、加速度、跃度、压力角、节曲线曲率、局部偏置系数、滚子中心与接触点均带单位或在列名中给出。 |
| `profile.svg` | 毫米尺寸的单条闭合外廓折线。SVG 坐标向下，已将 CSV 的 y 坐标取反。打印选 100% 并核对实际刻度。 |
| `report.json` | 查看最差点所在段、角度及左右侧，超限行数，以及每个运动接头两侧的加速度和跃度差。 |

## 写运动表

复制 `examples/index-wheel.json`。基圆和滚子均填**半径**，尺寸用 mm。恒速驱动从固定坐标系看顺时针旋转，从动件沿固定 +x 轴直动。凸轮坐标系中，滚子中心自 +x 逆时针绕行。起始升程为零。每段指定 `span_deg` 和绝对终点 `end_mm`，所有段总计 360°，末段回到零。停歇期间终点应等于前段终点。限制角 `pressure_limit_deg` 由设计者指定。

| `law` | 运动与接头含义 |
| --- | --- |
| `dwell` | 等位移，所有角导数为零。 |
| `harmonic` | 简谐。连接停歇时速度连续，加速度有跳变。 |
| `cycloidal` | 摆线。连接停歇时速度、加速度连续，跃度有跳变。 |
| `345` | 五次多项式。两端一、二阶导数为零。 |
| `4567` | 七次多项式。两端一、二、三阶导数为零。 |

角度输入和报告使用度，解析微分按弧度计算。匀角速率 ω = 2π rpm / 60。逐阶角导数乘以 ω、ω²、ω³ 得到时间导数。段接头在 CSV 中保留两个单侧值，0°/360° 为同一机械位置。在加速度跳变处，瞬时经典跃度无定义，两侧输出分别表示相应段的极限。取轮廓点时使用 `side != left`，最后闭合。另存工程时保留原 JSON 运动表。

## 几何与诊断

令 r = Rb + Rr + s，节曲线 P = (r cos θ, r sin θ)。P′ 的左单位法向 n = (−P′y, P′x)/|P′|，接触点 C = P + Rr n。升程压力角取正，回程取负，tan φ = s′/r。仅在瞬时斜率为零时，向内直接扣除滚子半径才与法向偏置一致。

节曲线的有符号曲率 κ = (r² + 2s′² − r s″)/(r² + s′²)^(3/2)，凸圆弧取正。沿节曲线弧长微分，工作轮廓的切向因子为 1 − Rr κ。接近零时会形成尖点，负值表示局部偏置反向。程序把因子 ≤ 10⁻¹² 的采样行标为局部风险。压力角以绝对值与用户限制比较。逐段压力角峰值另用二分法求解驻点，结果和见证角度位于报告的 `segment_pressure_analysis`。在 `--fail-on-risk` 模式下，精算压力角超限、采样压力角超限或采样偏置风险均触发退出码 3。加密 `--step` 可复查曲率临界点及折线形状。采样步长可设 0.01° 至 30°，每段至少细分 8 份。角行计数不等于风险角区间长度。

模型假定刚体、无偏置、外盘单侧接触和恒转速；零滚子半径可检验点从动件极限。结果用于局部几何研究。全局轮廓自交、非相邻滚子干涉、闭合力、应力、摩擦、弹簧、间隙、机床公差及加工变形均需另行分析。自由选择的离散网格不能保证捕获连续域的极值。带风险的 SVG 显示数学偏置曲线，可能含回环。

## 在两个采样点之间查找峰值

```sh
python3 -B camfolio.py examples/between-rows.json --step 30 --out build/coarse --fail-on-risk
python3 -B camfolio.py examples/metu-pressure.json --out build/metu --fail-on-risk
```

第一组的简谐升程很陡。粗网格最大值 56.1550° 低于 56.4° 限值，但逐段驻点计算在驱动角 24.0267° 找到 **56.6477°**。即使 CSV 中超限行数为零，程序也返回 3 并保存见证。第二组固定运动表和 10 mm 滚子，得到满足 26° 压力角条件的基圆半径下界 **50.367885 mm**。报告同时提供决定下界的角度。这个尺寸只涉及压力角；曲率、干涉和载荷还需单独核算。[推导与复现](docs/peak-equation.md) · [粗网格见证](evidence/between-rows-report.json)

## 一个会改变判断的中点近似

METU 课件例 8.3 用中点速度和中点半径估计最大压力角。对于对称升程，中点速度最大，但半径仍在增长。对 s′/r 求导，在中点 s″=0，导数为 −(s′/r)²，仍在下降。按课件的 40 mm 摆线升程、120° 转角、50 mm 基圆和 10 mm 滚子复算，中点值 **25.523°**，全升程峰值 **26.109°**，跨过题设的 26° 限值。[METU 例 8.3](https://ocw.metu.edu.tr/pluginfile.php/3960/mod_resource/content/11/ch8/8-4a.htm)

![左图比较中点和实际峰值，右图按升程与节圆半径比显示四种运动律的中点误差](evidence/study/pressure-study.png)

预先确定 4 种运动律、3 个升程与初始节曲线半径比、3 个升程转角，共 36 组。用独立表达式和一维搜索计算参照峰值，再以整段 2049 点网格核查。在升程比至少 0.5 的 24 组中，14 组的中点低估达到 0.5°，另 10 组未达到。128 等分的最大绝对误差为 0.001693°。结果只覆盖这些运动律和参数。镜像回程的绝对压力角按相反相位与升程相同，停歇值为零。原始表保留每组的中点估计、8/32/128 网格、参照峰值、相位和误差。[冻结方案](docs/protocol.md) · [144 行原始结果](evidence/study/measurements.csv) · [判据结果](evidence/study/decisions.json)

研究的完整周期检查使用与导出相同的采样器，逐一运行 36 套升、停、回、停运动表；每套比较 129 对镜像点。22,272 行中，停歇压力角均为零，升回程反向相加的最大残差为 3.55 × 10⁻¹⁴°。每种设计的四段行数、镜像、闭合及峰值对照均可查阅。[整周核查表](evidence/study/full_cycles.csv)

## 使用依据与参考差距

- 2008 年，Hoorfar、Najjaran 和 Cleghorn 报告了机构课程上使用 CamDesign 的过程。研究者用表格、图形和欠切示例帮助学生读出运动段的问题，并讨论修改尺寸。Cam Folio 把接头两侧和局部曲率写入可复算表格，当前主要差距是从动件类型、交互动画及自动调整几何尺寸的能力。[ASEE 教学论文](https://peer.asee.org/a-teaching-tool-for-design-and-analysis-of-cam-and-follower-mechanisms.pdf)
- CMU 的机构学教材把滚子中心的反转轨迹和各滚子位置的切线包络分为两个步骤。本项目实现居中直动外盘的法向偏置。其余从动件型式、偏置机构和内包络超出本模型范围。[CMU，第 6 章 §6.5.3](https://www.cs.cmu.edu/~rapidproto/mechanisms/chpt6.html)
- METU §8.4 给出压力角尺寸估算和曲率检查例题。本项目以逐段整角域扫描复核其基圆选择，并保留该题输入、数值参照和拒绝准则。教材另讨论偏心从动件和回程闭合力。[METU 课程材料](https://ocw.metu.edu.tr/pluginfile.php/3960/mod_resource/content/11/ch8/8-4a.htm)
- AutoCAD Mechanical 2016 帮助文档记录了实际设计流程，从转动方向、滚子和运动段输入，到位移图、凸轮图和 DXF/NC。Cam Folio 的输入和结果可由命令行重放。该 CAD 软件的负荷材料数据库、强度计算、三维实体及 NC 导出属于其专业模块。[Autodesk 2016 操作说明](https://help.autodesk.com/cloudhelp/2016/ENU/AutoCAD-Mechanical/files/GUID-D68E50F5-DFBE-4F2C-9584-2AB68E40ACF7.htm)
- 一位机械工程社区提问者希望将 SolidWorks 滚子凸轮轮廓改为在 MATLAB 中绘制；回复描述了交换点坐标再拟合曲线的工作方式。我们推断可重复导出的接触点能减少手工搬运，未测量操作时长。实际可核查的改善是一次运行同时得到毫米轮廓和可重新导入的 CSV，并可定位同一角度的压力和接头侧别。以上公共材料于 2026-12-02 查阅。[用户工作流原帖](https://www.reddit.com/r/MechanicalEngineering/comments/gf899r/i_need_the_equations_of_the_coordinates_of_a_cam/)

## 复现与来源

```sh
python3 -B tests/v0_probe.py
python3 -B -m unittest discover -s tests -v
python3 -B study.py --out build/study
```

将生成的三个研究数据文件与 `evidence/study/` 同名文件比较。可选图表重绘使用 Matplotlib 3.10 及 `python3 -B plot_study.py`。数值验证涵盖法向正交、等距、等半径解析解、尖点与凹曲率、运动律导数、转速缩放、接头单侧值、SVG 坐标和毫米比例、输入错误与退出码。[阶段记录](docs/iterations.md)

项目设计与实现由 Cam Folio 项目负责人（本批次 P16）完成。源代码、两份初始原创运动表、研究方案、合成测试、原始数表和图均为本项目原创，采用 MIT 许可。另附的 `metu-pressure.json` 按 METU 例题重建升程，`between-rows.json` 将独立复核提出的简谐参数换为同节圆半径的外盘实例。引用资料用于核对定义与案例，未收录第三方图表或程序。[许可](LICENSE)
