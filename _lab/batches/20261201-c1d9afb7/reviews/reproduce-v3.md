# P01–P04、P16 独立终审及 P13 排序复查

审查人 `/root/review_reproduce`，未参与项目实现。P01–P04 和 P16 的受审代码为 `870383fa821f86b17f5f88fa9173595caf10ca04`；P13 为 `117dcc63b63f210b523469dbeea8f6460de1dd67`。以下结果由审查人于 2026-12-02 在 Linux x86_64、CPython 3.12.14、NumPy 2.3.5 下实际运行。用 `git archive` 从指定版本分别提取六个项目，输出写入新的 `/tmp/c1-rev-repro/v3/out`。下方各命令都从对应项目目录运行，`$OUT` 指上述输出目录。

## P01 薄膜带宽

`python -B fringe.py study --out "$OUT/p01"` 的 grid.csv、verdict.json 与原始归档逐字节一致。`python -B validate_band.py --out "$OUT/p01-extra"` 的 held-out.csv、reference-grid.csv 也与 V3 归档逐字节一致。14 项单元测试通过。

重测 V1 的混叠反例：`python -B fringe.py case examples/thick-film.json --samples 512`，分别替换为 1024 和 4097。前两次均给出采样 R=0.04、连续带均值 0.20661157024793386、诊断 `disagrees`。4097 点的 R=0.2066115702479538，诊断 `agrees`。连续均值与预期整周期的非相干基线相符。原始 105 组在 1024 点的最大偏差为 4.152×10⁻⁷。另以 mpmath 45 位精度、每带 16 段，用实数特征导纳的功率分式直接自适应积分。入射/基底折射率 1.21/1.43、中心 513 nm，`(n1,d_nm,b)` 为 (1.72,120.5,.27)、(3.1,442.1,.17)、(4.6,274.2,.49)、(1.12,39,.001)。四个带平均参考值与独立积分最大差 3.24×10⁻¹⁴，四例均小于各自报告的截断界。

**结论。** 原 P01-R1 的两个假收敛点都能由新版输出识别。主假设和拓展数据支持所声明的无损材料、均匀波数带结论。尾项界只计级数截断。

## P02 等待与老化

运行 `python -B orbit.py study --out "$OUT/p02"`，`diff -r evidence/primary "$OUT/p02"` 退出 0；`python -B sensitivity.py sweep --out "$OUT/p02-extra"` 后对 evidence/sensitivity 作相同核对也退出 0。8 项测试通过。128 条到达、两类时长、七个策略配置产生 1,792 次探索重放。按原始表重新分组，256 个环境/种子/时长组合内，FIFO 和年龄 0 的总等待、高/低类 P95 全部相同。混合时长突发下，年龄 12 减严格优先的总等待在 −1488 至 +1086。三任务手算例交换 0.25 与 10 的服务时长，FIFO 减严格优先从 −9.75 变为 +9.75。

`orbit.py replay --witness --out "$OUT/p02-witness"` 后将其 arrivals.csv 用 `replay --input` 再导入另一目录。两次 CLI 输出同一 SHA-256 `b23d9f9011a7ff13e301529705daf025678ce3d3202d64e43ab3e4f1c8f631d4`。66 条到达、198 条调度按数值和标识逐项相同。对这两个往返目录直接做文本 diff 仍有差异，来源为 1 与 1.0 等数值的字符串拼写。

**结论。** 原 P02-R1 的轨迹摘要问题已闭合。变量时长反例验证总等待守恒的等时长条件。主试验在已登记配置上得到相同结论。

## P03 抗积分饱和

运行 `python -B bench.py sweep "$OUT/p03"` 与 `python -B tracking.py study "$OUT/p03-extra"`，四份输出 cells.csv、summary.json、pairs.csv、strata.csv 均与各自原始归档逐字节一致。12 项测试通过。独立从 2,016 个配对的 IAE 列重算 `1−IAE_tracking/IAE_plain`。45 s 跟踪时，长驻留 64/64 达到 20% 门槛，中位改善 87.4936%。100000 s 时 0/64，中位 0。15 s 跟踪时，驻留 30 s 的 32/32 个条件恶化，驻留 60 s 的 32/32 个条件改善。

**结论。** P03-R1 的极慢跟踪现已进入拓展数据。30 与 60 秒的符号变化成立；对两点之间的每个工况转折时刻、模型以外的热设备没有观测依据。

## P04 编辑距离

依次执行 `python -B experiment.py`、`python -B width_study.py`、`python -B frontier_study.py`，分别保存并用 cmp 与 evidence/experiment.json、widths.json、frontiers.json 对照，全部逐字节一致。8 项单元测试通过。

独立重测原始边界。32 个 a 对 32 个 b，k=16 用 784 格/65 槽，k=17 用 814 格/66 槽，k=31 用 1024 格/66 槽而仍拒绝。新增早停法处理 128 长输入，5 个集中在前部的替换用 35 格；相同替换移至末尾用 1132 格。对 `XXabcdefgh` 与 `abcdefgh`、k=2，回查 29 个槽，正确返回 2。再用任意精度整数的 Myers 位向量算法独立求准确距离。以 random.Random(695112)，从 `🙂ab界é` 有放回抽取两串，长度各由 randrange(42) 给出，运行 800 对。逐对检验去重阈值 0、1、max(0,d−1)、d、d+1 及新抽的 randrange(42)；4,705 个比较均与阈值答案一致，早停的递推格数也均不超过固定带。

**结论。** P04-R1 已在宽度研究中体现。早停收益依赖差异出现位置。上述指标计格与行槽，无法据此直接推断速度或进程内存。

## P16 桁架复现、机制反例与预注册留出试验

依次执行以下命令并逐字节比较。13 项单元测试通过。

```sh
python -B benchmark.py > "$OUT/p16-sweep.csv"
cmp evidence/v1/sweep.csv "$OUT/p16-sweep.csv"
python -B panel_benchmark.py > "$OUT/p16-grid.csv"
cmp evidence/v3/panel-grid.csv "$OUT/p16-grid.csv"
python -B lattice.py examples/three_joint.json > "$OUT/p16-tri.json"
cmp evidence/v1/three-joint.json "$OUT/p16-tri.json"
python -B lattice.py examples/crossed_panel.json --work east west > "$OUT/p16-mut.json"
cmp evidence/v3/mutual.json "$OUT/p16-mut.json"
python -B -m unittest discover -s tests -q
```

三角形原网格的 99 个工况为 45 个常规、36 个病态警示、9 个数值拒绝、9 个机构。45 个常规条件最大相对杆力及顶点位移误差分别为 1.572×10⁻¹⁵、1.701×10⁻¹⁵。矩形 27 个工况与其力法基准的最大杆力误差 7.163×10⁻¹² N；外功减两倍应变能的最大绝对差 4.108×10⁻¹⁵ J。

**额外反例。** 在 crossed_panel.json 的四节点六杆上增加 E=(1,−2)，仅以 AE 连接到有铰支座的 A，增加一根 70 GPa、100 mm² 杆，保留原支座。此时 7 根杆加 3 个支承方向恰等于 5 节点的 10 个平面自由度，但是新增节点可垂直于 AE 运动。CLI 经标准输入返回状态 2、`mechanism`、7 个自由方向、秩 6、缺失 1。报告模态仅 E.x=1、E.y=0.5，与杆向量 (1,−2) 的点积为零，全部杆伸长残差为 0。全局杆/约束数刚好满足计数仍可有局部机构。

**事前冻结的非矩形新工况。** 协议提交 `272c2b749f4b0be93661198a4a212e42cd895eed` 远端推送后，才由审查人执行，受审代码与前述固定提交相同。[冻结协议](truss-holdout-protocol.md) · [独立计算程序](truss_holdout.py) · [全部输入、预测、力法结果、误差与配对](truss-holdout-data.json)

复跑时安装 mpmath 1.3.0，并与受审 CLI 使用同一 Python。以下由仓库根目录执行。

```sh
python -B _lab/batches/20261201-c1d9afb7/reviews/truss_holdout.py frame-lattice--c1d9afb7--p16/lattice.py > /tmp/p16-independent.json
cmp /tmp/p16-independent.json _lab/batches/20261201-c1d9afb7/reviews/truss-holdout-data.json
```

参考解用 55 位十进制精度，在节点两端按拉力朝向对端分别列自由节点平衡方程。移去 BD 得五元静定解，再令 BD 受单位张力求出一维自应力。对所有静力可容许杆力沿该方向令互补能量的一阶导数为零，取得实际杆力。五个独立单位虚载再给出五个位移作额外对照。主求解器仅通过公开 CLI 调用；参考计算完全独立于其刚度组装代码。

| 预注册量 | 比较数 | 最大绝对误差 | 门槛 |
|---|---:|---:|---:|
| 独立力法与求解器杆力 | 144 个杆力 | 3.411×10⁻¹³ N | 10⁻⁶ N |
| 六杆面积同乘 7 后的杆力 | 12 对工况 | 4.548×10⁻¹³ N | 10⁻⁶ N |
| 面积乘 7 后位移与原位移的 1/7 | 12 对工况 | 4.744×10⁻²⁰ m | 10⁻¹⁰ m |
| 两荷载的互等功 | 6 个几何 × 两种倍率 | 2.776×10⁻¹⁷ J | 10⁻¹⁰ J |

24 个工况全部通过。额外的独立单位虚载位移与 CLI 位移最大差 2.169×10⁻¹⁹ m。脚本 SHA-256 为 `eb0d4d2c6beebd1ca8d41a8d71f5e0cf73fa7408af1b260988fcfe0686064825`，数据 SHA-256 为 `c3b8df5acd5e7e5d4fbc8b0d2f338115a4afdee761a783b94265a6882421d765`。

**结论。** 此次独立验证覆盖偏心三角桁架、九个矩形、六种全新非矩形与一个局部机构。误差证据对应小变形、轴向线弹性、平面理想铰接模型。新增几何为冻结的确定性案例。

## P13 优先表独立复查

用固定模型的公开 CLI 执行 `python3 -B tagger.py evaluate evidence/model.json.gz data/en_atis-ud-test.conllu.gz --review-budget 100`，完整 JSON 与 evidence/v3-budget100.json 逐字节一致。12 项测试通过。

独立解析随包测试 CoNLL-U 的整数词元行，保留句内原顺序和 UPOS 金标，将 586 句写成逐句空格分词表。分别用 `tagger.py tag MODEL INPUT -o all.tsv` 和 `tagger.py queue MODEL INPUT --limit 100 --worksheet -o top.tsv` 生成完整预测和实际工作表。按 (句号,词号) 连接金标并逐项确认字面词形，然后按完整表的八位小数分差稳定排序。未调用 evaluate 或 queue 的内部选词函数来重算指标。

6,580 词、70 个错误；实际工作表 100 个词的位置和先后顺序均与独立排序相同，其中 38 个错误、62 个正确。其余 6,480 词还有 32 错，覆盖率 38/70=54.286%。最低两名 o'hare 和 which 均为正确项；第 100 位 connect 正确，分差 4.67477135，第 101 位 landing 错误，分差 4.79121365。最高排至第 2201 位才出现的遗漏错词 coach 分差为 16.87120029。第 472、473 位均为 is，分差同为 10.23327510，原文更早的 (91,1) 正确，(121,1) 错误。临界预算下，原文顺序能决定命中哪一个同分词。

**结论。** K=100 的数量与实际输出吻合，低分差可以优先安排人工时间。分差没有经过置信概率校准；真实人员是否能发现并纠正这些错误，本实验没有测量。

## P16 末次修正的独立复测

最终受审提交为 `c67c3b9d000d0387d139e16d7d9d502154f8660e`。从该版本用 `git archive` 新提取 P16 至 `/tmp/c1-rev-repro/post-v3/src`，与上述 V3 首轮快照分开。用原样的 `truss_holdout.py` 指向新提取的 lattice.py，再将完整输出与 truss-holdout-data.json 作 cmp，退出 0，SHA-256 仍为 `c3b8df5acd5e7e5d4fbc8b0d2f338115a4afdee761a783b94265a6882421d765`。24 个斜四边形工况的 144 个杆力、独立参考值、位移和 12 对面积缩放结果全部逐字节相同。脚本中预置的 solver_revision 字段记录首次协议指定的提交，本段记录这次实际传入的新版 CLI。原有 99 行三角形与 27 行矩形两个实验表也逐字节相同。`python3 -B -m unittest discover -s tests -q` 通过新版全部 19 项测试。

**独立的极浅双杆反例。** 审查人使用 L=(−2,0)、R=(5,0)、C=(1.25,h)。L、R 两向固定，仅连 LC、RC，两杆 E=50 GPa、A=200 mm²，C 受 (−31.5,17) N。自由节点的两行未归一化杆方向为 (3.25,h)、(−3.75,h)，其行列式恰为 7h。以 `Fraction.from_float` 核对每个实际送入 CLI 的二进制浮点高度。h>0 必满秩；h=0 时允许 C 竖向运动。

| 高度 h（m） | CLI 观察 |
|---|---|
| 2⁻³ | 成功求解，退出 0 |
| 2⁻²⁸ | 数值病态，退出 2 |
| 2⁻⁵⁵、2⁻²¹⁸、2⁻⁶⁰⁰、2⁻¹⁰⁷⁴ | 全部返回数值病态，几何秩 2、零空间维数 0 |
| 0 | 返回机构，几何秩 1、零空间维数 1，模态仅 C.y=1 |

**最终判断。** 末次修正清除了双杆的假机构，连最小正双精度高度 2⁻¹⁰⁷⁴ 也保留了非零几何秩。按数值条件拒绝极浅模型与解析行列式相符。高于这一数量级的已登记斜四边形各项指标与初次结果逐项一致。

## P16 大坐标平移修订 · 最终交付版本

**受审提交为 `467f883e1ad8f065f00f061d05e4f86c3627fb4d`**。本节取代上节对“最终”版本的指称。冻结的留出协议及判据沿用原版本，审查人从此提交单独提取 P16 源码，使用同一盲测程序和六种几何重跑。[最终版全部数据](truss-holdout-467f883e.json) · [原始协议](truss-holdout-protocol.md) · [首次留出试验结果](truss-holdout-data.json)

**大平移反例。** 取 A=(0,0)、B=(9,0)、C=(4,7) m，A 铰支、B 竖向滚支，三根杆均为 E=70 GPa、截面 100 mm²，载荷集中于 C，为 (180,−450) N。给各坐标加相同的 (s,−s)，整数坐标直接编码入 JSON。由绕 A 力矩平衡可得 B 竖直反力 340 N，再由 B 处节点平衡得 AB 拉力 242.857142857 N。上一版本 c67c3b9d 在 SI 制中 s=2⁵⁴ 时错误报告 AB=202.5 N，s=2⁷⁰ 时返回 coordinate_resolution。最终版在 m-N-Pa、mm-N-MPa、m-kN-kPa 各试 s=0、2⁵⁴、2⁷⁰、−2⁷³（s 以对应输入长度单位表示）。12 项均求解成功，全部杆力相对逐节点手算的最大绝对误差 1.279×10⁻¹³ N，每种单位制下的位移与原点版本逐项相同，最大力矩残差 4.548×10⁻¹³ N·m。前述独立非对称双杆的 2⁻³、2⁻⁵⁵、2⁻²¹⁸、2⁻⁶⁰⁰、2⁻¹⁰⁷⁴ 和零高度在本版本也复测通过。

**留出复跑。** 24 个工况、144 个杆力、12 个面积配对全部通过既定门槛，所有输入和独立参考结果与首轮逐项相同。四项最大误差依次为独立杆力 3.411×10⁻¹³ N、面积配对杆力 5.116×10⁻¹³ N、位移七分之一 6.099×10⁻²⁰ m、互等功 1.111×10⁻¹⁶ J。55 位单位虚载法与 CLI 的最大位移差为 2.169×10⁻¹⁹ m。原实验的 99 行三角表、27 行矩形表与原归档均逐字节相同；本次留出数据与第一次留出数据有 4/24 个工况出现浮点末位变化，全部来自 c=−0.6、d=0.8。相对于首次计算，杆力最大变化为 4.548×10⁻¹³ N，位移最大变化为 1.627×10⁻¹⁹ m。新版单元测试 23 项全部通过。

**最终数据的重放与身份。** 在受审提交的 P16 目录中执行 `python3 -B /path/to/reviews/truss_holdout.py lattice.py > /tmp/p16-rerun.json`。原始输出 SHA-256 为 `5903a36b93c3b8de188acc5ab1a5e86474f0c066014aa342fef549deb792dfa5`。原脚本内置 solver_revision 表示首次协议的受测提交。新归档仅更新该元数据字段，如下生成；其 SHA-256 为 `19c67f11e1e356e1e7c975c36f860a581b638ffa82d2e9eb66a18f0a4ff6d20f`。

```sh
python3 - <<'PY' > /tmp/truss-holdout-467f883e.json
import json
with open('/tmp/p16-rerun.json', encoding='utf-8') as stream:
    data = json.load(stream)
data['solver_revision'] = '467f883e1ad8f065f00f061d05e4f86c3627fb4d'
print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))
PY
```

**最终判断。** 该版本通过预注册的全部留出判据。其大整数平移得到与原点一致的物理答案，极浅非零双杆及零高机构仍能正确区分。
