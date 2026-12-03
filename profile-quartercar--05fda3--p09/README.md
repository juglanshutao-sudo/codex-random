# 里程平整度

把左右轮迹的纵断面 CSV 变成能追到采集原始行的平整度报告。输入规则采样间距、单位、物理分段界线和桩号换算，输出分段 IRI、共同轮迹平均、短窗峰值、缺测区间和模型复位位置。适合复核断链换桩、跨文件连续采集和单侧断测的路段。

## 跑一遍 120 m 双轨样例

需要 Python 3.10+、NumPy 和 SciPy。在本项目目录执行。缺依赖时先运行 `python -m pip install -r requirements.txt`。

```sh
python roadiri.py examples/job.json examples/survey-a.csv examples/survey-b.csv \
  --output report.json --audit intervals.csv
python -m unittest discover -s tests -v
```

[已生成的报告](examples/report.json) · [逐区间审计 CSV](examples/intervals.csv) · [采集 A](examples/survey-a.csv) · [采集 B](examples/survey-b.csv) · [项目口径](examples/job.json)

这组原创模拟断面在 66.5 m 置入突起，44 m 接文件，60 m 换桩。分析员可从双轮最高的 7.62 m 窗回到第二份采集表第 80–111 行。该窗物理范围 63.50–71.12 m，对应“短链后”12033.50–12041.12 m，双轮结果 10.319 m/km。若要回看右轮的中断，打开第一份表第 125–143 行；两端之间有空高程。两端相距 4.50 m，这段右轮和共同轮迹没有统计行程。

| 120 m 示例 | 左 | 右 | 双轮共同里程 |
|---|---:|---:|---:|
| 可计里程 m | 113.50 | 109.00 | 109.00 |
| IRI m/km | 3.083 | 2.800 | 2.949 |
| 完整 7.62 m 候选窗数 | 364 | 316 | 316 |

另有 56–58.5 m 按项目要求免计、88–92 m 双轮采集中断。报告中的 117.50 m 是统计允许里程，缺测会进一步减小各自的有效分母。示例数据可用 `python tools/make_demo.py` 重新生成。

## 输入约定

CSV 表头须为 `distance,left,right`。每行是一处采集距离和两侧标高。未知标高留空。按真实行驶顺序给出文件；使用跨文件连续的物理距离，多文件可以共用一个数值完全相同的端点。冲突、重号、倒序和非有限数值会报出位置。报告用 F1、F2 等标识命令行的文件顺位，冒号后是 CSV 原始行号，表头计作第 1 行。

| JSON 字段 | 解释 |
|---|---|
| distance_unit / elevation_unit | CSV 两种量各自的单位，可选 m、mm、cm、km、ft、in |
| sample_step_m | 实际标称采样间距，单位 m，最大 0.25 m；容许相对误差 1e-5。间隔达到 1.5 倍标称步长即标为采集断档 |
| segment_edges_m | 严格递增、落在采集范围内的分段边界。第一与末边界也是全线报告和短窗搜索的边界 |
| window_m / window_step_m | 短窗的物理长度与滑步，单位 m。首窗从首段起点开始，只索引完整且未排除的窗；最大值在 1e-9 m/km 绝对容差加 1e-12 相对容差内并列时选最早起点。每作业至多一百万个候选起点 |
| event_threshold_m_per_km | 可选，严格正数。给定后逐侧和双轮把达到阈值的完整短窗归并为全部局部事件 |
| stations | 可选，按物理位置递增的换算锚点；每项含 at_m、station_m、唯一 branch 和 direction（+1 或 −1）。第一锚点之前显示未知分支。到达新锚点后即用新换算，跨界区段返回分支列表 |
| exclusions_m | 可选，免计范围数组；区间在物理采集轴上，可交叠，工具会求并集。免计时车辆状态照常传递 |
| init_m | 可选，每段连续轮迹开头据以估算起始坡度的距离，默认 11 m。与论文作者程序对照时取 0.5 秒对应的 11.111111… m |

JSON 所有带 `_m` 的距离都用米。模型逐侧读取包含分段边界之前的连续采集数据，所以可把真实采集前导段放在首个统计边界之前。整段不足 `init_m` 时没有足够观测初始化，该侧返回空值及原因。可用 `python roadiri.py examples/job.json examples/bad-order.csv` 检查错序输入，退出码 2，并指出 F1 第 4 行。

## 计算及审计

黄金车以 80 km/h 行驶，簧上质量归一化后轮胎刚度 653 s⁻²、悬架刚度 63.3 s⁻²、阻尼 6 s⁻¹、非簧载与簧载质量比 0.15。四个状态表示簧载与非簧载垂直位移对行驶距离的导数及它们的时间导数。起始时两质量采用同一初始坡度、导数为零，初始坡度由连续起点至指定初始化距离的原高程差线性取值。使用矩阵指数准确推进恒坡输入；Sayers 离散累计在每个区间末取两质量响应坡度差绝对值乘采样间距。行程除以有效行驶距离再乘 1000，单位 m/km，也等于 mm/m。

0.25 m 轮胎基长以最接近的整步数 k 实现，半数向上、至少一步。每个输入坡度为前向 k 个原始坡度的平均值，在当前区间推进一步。末尾 k−1 个没有足够前向支持的区间标为 filter_tail。每次真正断测从下一连续段重新平滑、初始化；换桩、分段、文件边界或免计本身不会重启。切线落在一个采样区间内部时，按重叠距离比例分摊该离散区间的计算行程。

报告的 sections、overall 各有 left、right、paired。paired 仅在同一位置两侧都有行程时取两侧平均行程再按共同里程求 IRI。covered_m 为零时 iri_m_per_km 为 null。short_windows 返回每个对象的完整窗数及其中最高的窗，只有项目给定的滑步起点参加比较。unavailable 分类记录 acquisition_gap、missing_endpoint、short_initialization 和 filter_tail。runs 给出每次可连续模拟或初始化不足的点列范围。逐原始区间的审计表记录应用统计排除**之前**的状态与行程；统计排除的坐标边界保存在 JSON，允许运算后重分段。

## 查找一条长路上的多个粗糙位置

在配置中填入项目指定的 `event_threshold_m_per_km`。打开 short_windows 中对应轮迹的 events，按里程查看每个位置。一个事件是达到该阈值的完整短窗在物理里程上的相交或接触并集。事件覆盖内可以包含不足阈值的**其他起点窗**；qualifying_starts 按滑步连续的起点组列出所有实际达标的起点。窗口端点按配置中的十进制距离求出。窗端与免计边界恰好相接时仍可用，正长度的免计或缺测范围会隔开可用窗。section_overlaps 为输出表中从 1 起算的统计段号及物理交集，station_spans 记录每一桩号分支。事件及峰窗的 raw_bracket 均可回看原始点位。

```sh
python tools/reference_events.py --save local-events.json
```

上面命令读入论文附带的 544 m 单轮迹。示例设置 4 m 窗、0.25 m 滑步和 6 m/km 演练阈值，2161 个完整窗中有 173 个达标，覆盖 13 处。第 8 处覆盖 854.25–865.75 m，31 个达标起点，最高窗为 858.00–862.00 m，12.5113 m/km。该处横跨 860 m 分段界线及 861 m 演练换桩；同一处事件列出两个分支。原始公开样本未标识轮迹方向，演练将其载入 left 列，right 留空。报告引用的是带表头的转换后 CSV，原两栏文本行号为该行号减一。[完整事件表](examples/reference/events.json) · [演练配置](examples/reference/event-job.json) · [独立滑窗比较](docs/evidence/v3-reference.txt)

## 复算公开参照

数据与来源随项目附在 [参考断面](examples/reference/SOURCE.md)。用下面命令复算作者原始程序；此对照另需 Matplotlib。上游脚本在导入时读取命令行，复算脚本会在临时目录构造等价输入，加上完全对齐的参数。项目本身的常规测试可离线复算前三段。

```sh
git clone https://github.com/michalsorel/iri.git iri-reference
git -C iri-reference checkout dcd1e58df7e34f42684978efc884f42320df92eb
MPLBACKEND=Agg python tools/compare_oracle.py iri-reference
```

公开断面与其人工镜像分别比较了 27 个 20 m 段，最大绝对误差均为 1.86×10⁻¹¹ m/km。实测条件、公共资料依据、外部验证边界见 [证据](docs/evidence/README.md) 和 [设计与验收](DESIGN.md)。工程合同的滤波、前导、采样与分段约定需单独核对。

[独立评审与修复复验](reviews/README.md)

[本批数据、作品材料和依赖的来源与使用条件](../_lab/batches/20261202-05fda3b412/sources.md)
