# 临界点环绕簿 · Nyquist Witness

V3 已通过独立复验。[独立终审与冻结版本](REVIEW.md) · [演示或实验产物](evidence/v3/lesson-four/summary.csv)

这个离线实验供反馈控制课程复现一个看似稳定的频率响应。打开 [课堂样例](examples/lesson.json)，在每种方法都调用 48 次频率响应的条件下，固定频网在 K=0.05 时推断闭环稳定，自适应法推断有两个右半平面根。直接求解特征多项式得到两个右半平面根。两个方法使用完全相同的有限闭合轮廓。

## 运行

需要 Python 3.10+ 和 NumPy（实际运行环境为 Python 3.12.14、NumPy 2.3.5）。在本目录运行，输出目录可自行指定。

```sh
python -B run.py examples/lesson.json --out replay
python -B run.py examples/boundary.json --out replay-boundary
python -B run.py examples/adaptive-miss.json --out replay-miss
python -B run.py examples/repeated-pole.json --out replay-axis
python -B run.py examples/repeated-closed-loop.json --out replay-double --methods fixed anchored_static unanchored_adaptive adaptive
python -B run.py examples/lesson.json --methods fixed anchored_static unanchored_adaptive adaptive --out replay-four
python -B experiment.py --out reproduced
python -B ablation.py --out reproduced-ablation
python -B verify.py
```

输入的实系数按 s 的降幂排列；分母支持一至八阶，分子非零且次数更低。输入应是已约去公因子的模型。gains 是实数配列，omega_min 是首个正频率，radius 是半圆半径亦为正频率上界，频率单位 rad/s。budget 是单次估计可用的真实复数传递函数求值次数（8 至 10,000）。可把样例 JSON 复制后替换数值作为自己的课程实验。每次运行请给不同实验指定各自的输出目录。

[课堂演示原始输出](evidence/demo/summary.csv) 列出每组增益的 P、W、估计 Z 和 reference_z。先遮住 reference_z 与 outcome，再比较相邻采样点，再展开独立答案。每行 contour 指向实际顺序的 CSV，s_re、s_im 是输入轮廓，l_re、l_im 可直接导入散点连线图绘制 L 平面，在 (−1,0) 标出临界点。f_re、f_im 对应 1+L；accumulated_turns 是从起点到该行的累计圈数。reflected=1 的行来自共轭重构。可以逐行重放 [固定轨迹](evidence/demo/gain-01-fixed.csv) 和 [自适应轨迹](evidence/demo/gain-01-adaptive.csv)，对比拐点。

## 如何解释结果

轮廓从 0 上行到 jR，经右圆弧到 R，镜像返回 0，为顺时针。W 取响应曲线逆时针为正，Z=P−W。P 是分母根中实部为正的个数。外边界通过三角不等式核对：归一化首项大于所有低阶分母项与闭环增益分子项的绝对值之和。这保证半径之外既无开环极点也无闭环零点。保守检验失败时，扩大半径重跑。

固定网在 [omega_min,R] 等对数取样，另加 DC。自适应网使用同一上半圆配置，从少量全频带点及开环复极点的中心频率与一个线宽的邻点出发。每轮在当前相位变化大、弦靠近原点、之前中点偏折大或频段较宽处插入实际中点。两边均用实系数共轭恢复下支。R 的确定、开环分母求根、边界检查、排序以及独立评分不计入传递函数求值预算，因此本实验比较采样效率，未比较总运行时间。

| status | 可作出的判断 |
|---|---|
| stable / unstable | 折线及局部质量规则支持的经验判断。z_est 是相应的右半平面根数。 |
| critical_point | 频响碰到临界点或在数值阈值内。边界实虚分量独立核对，也可发现网点间的精确穿越。 |
| open_axis_pole | 在容差内发现虚轴开环极点，本程序选择报告未决。 |
| response_unresolved | 分母求值落到舍入误差范围内，或该点未能产生有限响应；已尝试的实际调用计入 evaluations。 |
| radius_unverified | 当前半径未通过包围整个相关根集的充分条件。 |
| budget_unresolved | 用尽预算后出现辐角跳变大于 2.7 rad、弦距小于 10⁻⁶、负根数估计或圈数不闭合。 |

status 为未决时 z_est 留空。w、z_raw 记录已完成折线的原始诊断量，提前终止时也为空。open_axis_omega 是开环疑似轴极点频率，boundary_omega 是闭环临界穿越频率。临界点检查把 D(jω)+KN(jω) 写成 E(ω²)+jωO(ω²)，只测试 ω=0 或两个实多项式在正实轴的共同零点。这个步骤不会计数闭环半平面的根；实验评分才调用完整 D+KN 的 NumPy 求根。开环轴极点检查对分母的奇偶项与导数求候选，可识别重复虚轴极点。独立评分先检查 NumPy 闭环特征根与导数给出的舍入敏感性。遇到不可靠的导数时，依据当前浮点系数的精确有理表示构造 Routh 表；表退化时用奇偶部公因子和 Sturm 符号变化辨认轴根，并在需要时比较轴两侧平移表的根数。reference_status 为 counted 时 reference_z 给出确定的参考根数，axis_boundary 表示实际轴根，unknown 表示没有得到参考结论。后两者的 reference_z 均为空。采样器有确定判断但参考未知时，outcome 为 unscored；对已确认轴根给出确定判断则记 wrong。采样器自己报告未决的行始终记 undecided。

## 配对实验

[预设协议](PROTOCOL.md) 记录了三项公开参照、主假设、发生器、验收和反证条件。每个三阶分母为 (s+a)(s²+2ζωs+ω²)，常数分子为 1。设分母为 s³+b₂s²+b₁s+b₀，临界增益由三阶 Routh 条件 Kcrit=b₂b₁−b₀ 给出。发生器用它构造样本，采样器仅接收多项式、K、频带与预算。评分的根数也须与生成器的解析预期一致。

选择 16 组尺度、4 种阻尼、3 个 K/Kcrit、3 种预算，合计 576 个配对。下表只给出预定主子组，即阻尼 0.001、0.01，增益倍数 1.02、1.4。每行有 64 例，列次序为正确 / 错误 / 未决。

| 每法调用数 | 等对数网 | 自适应网 |
|---:|---:|---:|
| 24 | 0 / 64 / 0 | 60 / 0 / 4 |
| 48 | 0 / 63 / 1 | 64 / 0 / 0 |
| 96 | 0 / 62 / 2 | 64 / 0 / 0 |

![三个预算下的样本判定](evidence/v1/outcomes.svg)

48 次时增幅为 100 个百分点，达到预定的 10 个百分点判据。16 个独立参数块净改善均为 4 例，双侧精确符号检验 p=0.00003052。主子组刻意选择容易漏圈的失稳侧；在全部 192 个条件（同一预算）中，48 次固定网有 81 正确、86 错误、25 未决，自适应网为 192 正确。阻尼 0.001 至 0.30 和稳定侧的逐条件计数在 [cells.csv](evidence/v1/cells.csv)，数值与系数见 [trials.csv](evidence/v1/trials.csv)，聚合与块内差异见 [summary.json](evidence/v1/summary.json)。

## V3 四组等预算消融

甲审发现，只在静态网中加入开环极点锚点就能挽回一部分失稳样本。V3 将这个因素与依赖已测响应的细分交叉，四种方法都可从命令行重放。表内为每组 64 例的「正确 / 错误 / 未决」，每种方法与每个样本均实际调用 48 次。

| 开环极点锚点 | 补点方式与命令行名称 | 初始种子 27411 | 新种子 27412 |
|---|---|---:|---:|
| 无 | 静态等对数 `fixed` | 0 / 63 / 1 | 0 / 63 / 1 |
| 有 | 静态等对数 `anchored_static` | 19 / 39 / 6 | 12 / 40 / 12 |
| 无 | 按响应细分 `unanchored_adaptive` | 38 / 25 / 1 | 39 / 23 / 2 |
| 有 | 按响应细分 `adaptive` | 64 / 0 / 0 | 64 / 0 / 0 |

对初始种子，固定使用静态网时，添加锚点多判对 19 例；已有响应细分时，添加同样的锚点多判对 26 例。无锚点时改用响应细分多判对 38 例，有锚点时多判对 45 例。两因素的差中之差是 7/64，约 10.9 个百分点。新种子对应差中之差是 13/64，约 20.3 个百分点。增益还取决于预算：增加到 96 次后，两种按响应细分的方法在两个种子的主子组均为 64/64，此时看不到锚点带来的额外正确数。第一次试验的 19/64 与甲审的独立静态实现一致。

两批合计 1,152 个四元组，每个四元组共用底层模型、增益、频带、弧段和求值预算。初始种子的消融使用原题库，可描述组合如何起作用；新种子检验了同一生成分布中的另外 16 个参数块。多峰系统与其他环路族仍待研究。[运行前的消融协议](evidence/v3/PROTOCOL.md) · [两种子与三种预算全矩阵](evidence/v3/matrix.csv) · [各阻尼与增益分层](evidence/v3/cells.csv) · [配对正确数的条件差异](evidence/v3/effects.csv) · [4,608 行原始判定](evidence/v3/trials.csv.gz) · [可逐点重放的四法课程样例](evidence/v3/lesson-four/summary.csv) · [作者再次运行所核对的文件摘要](evidence/v3/reproduction.txt)

## 失败与边界

* 在主假设之外进行了探索性反例搜寻。把增益放到临界点上方约十万分之一、阻尼置为 0.0005，每法限 16 次，同样的自适应策略也漏掉两根；固定与自适应都给出 stable。[反例输入](examples/adaptive-miss.json) · [实际结果与轮廓](evidence/adaptive-miss/summary.csv)
* 对 8/(s+1)³，精确交点为 ω=√3。两法在采样网点之外仍报告 critical_point；K=7.999 和 8.001 时，有界预算固定网均未决，自适应报告的 Z 由 0 变为 2。[边界增益扫频](evidence/boundary/summary.csv)
* 结果依赖平滑低阶有理系统及可利用的开环极点线索。在本题库之外，多峰相互抵消、极小阻尼和杂散整圈都可能避开局部检查。采样折线可支持教学比较，不能为实际装置给出稳定性保证。
* V1 的固定网与完整自适应网合并了极点先验和后续细分两项贡献。V3 的中间两组提供条件差异，数值仍依赖本题库与预算。频率单位、实系数、严格真有理与无时延等模型边界见开头。

## 迭代证据

| 阶段 | 已执行命令与结果 | 尚待处理 |
|---|---|---|
| V0 | `python -B v0.py` 使用 24、12,000、120,000 个正频点。在 K/Kcrit=1.01 时，前两者误得 Z=0，最密一组恢复 Z=2。在 0.99 时三网均正确。[原始终端输出](evidence/v0/stdout.txt) | 验证相同调用预算和边界处理，纳入 V1。 |
| V1 | `python -B experiment.py` 完成 1,152 行判定；`python -B run.py` 对上述三个样例各实际执行一次；`python -B verify.py` 检查符号、方向、费用、临界穿越、故障状态和样例重放。[自检结果](evidence/v1/verification.txt) | 独立评审发现三重轴极点除零，并要求分离锚点与细分贡献。 |
| V2 | 修复重复轴极点、舍入不可靠的除法和未决导出计数；`python -B verify.py` 覆盖 48 组重数/频率/方法、近轴与边界回归。[前后记录与命令](evidence/v2/NOTES.md) | 病态近轴情形可保守未决。 |
| V3 | `python -B ablation.py` 完成两个种子的四组消融、4,608 次判定。[实际运行输出](evidence/v3/stdout.txt) | 三名独立评审完成最终复验；结果适用于本三阶生成器。 |

乙审在最终复验中还发现，(s+2)² 的零导数使旧参考程序把四个正确判断记错。修订后的四法均从公开命令行输出 stable、Z_est=Z_ref=0、correct、48 次；回归同时覆盖左右半平面远轴重根、对称非轴根及真正的重复轴根。[前后输出与公开复现命令](evidence/v3/reference-recheck/NOTES.md)
