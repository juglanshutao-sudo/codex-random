# 版本与实验记录

## V0 · 能否把严宽度从排序误差分离

人员承诺为同一张表的两种决策提供可审计人数。技术难点是保留样本产生的负估计，并在零对象/零误差时定义分母。先写 evidence/preregistration.md。v0/probe.py 用 Fraction 做最小平衡方差分解。运行 python3 v0/probe.py 得到 evidence/v0.txt，三个人、两个评分者的加性例题在 k=1、2、4 时 G 都为 1，Φ 为 2/3、4/5、8/9。交叉相反的打分给出原始分量 −2、−2、4。任一误差超 1e-12 即推翻实现；这些例题通过。V0 只对内置矩阵演示。

## V1 · 公开算例到可交互面板

model.js 实现平衡 ANOVA 和整数面板预算，cli.js 支持任意文件。index.html、app.js、style.css 提供输入、即时报告、曲线、误差与方差审计。证据在 evidence/published-v1.json、evidence/reproduction/、evidence/desktop.png、evidence/mobile.png。独立复现用总平方和修正法和 Fraction 验证中心化计算，固定随机种子 485。运行 python3 tests/reproduce.py /tmp/rater-budget-v1 可复算共 19 个矩阵、228 行，三位小数符合公开基准且基线与 Φ 相差 0.289265。运行 node tests/boundaries.js 验证缺失格、非法目标、人数、零分母和预算边界。python3 tests/browser.py /tmp/rater-budget-v1-views 在 Chromium 上实操 1280×900 与 390×844：键盘提交 .9、24 得 4/23，切换预设、错误恢复通过。已查看两张截图，窄屏可见输入与结果，完整曲线和审计可以继续滚动。

本文的点估计对具体被抽中的评分者可能敏感。下一层应实测删除一位已观察评分者、重新拟合后人数要求怎样变化，标出只剩一人无法重估、超过预算和方差边界。这比再绘制一条类似曲线更能说明规划的脆弱性。本阶段为 V1，待独立审查后进入 V2。

## V2 · 重复行与真实微小的方差

三份独立评审均复现了重复行错误。七行相同的 [0,.1,.2] 在 V1 返回 G(1)=.4，误报 6 人达标；十五行 [0,1,4] 有同一错误；三行小数矩阵可能被标为 unreachable。evidence/v2/v1-counterexamples.json 保存修改前的实际数值。将输入双精度数对齐为整数二进制单位，平方和、均方差及方差分量分子以 BigInt 精确相减，最后还原量纲。数学零不需要阈值。三种重复行全部得到零对象、零残差，G 无定义，Φ 为零且目标不可达；转置的同列样例两系数均为 1。单独植入 2^-44 的行效应，再把全矩阵按 2^-160 缩放，两次的非零对象方差分别准确保留 2^-88 和 2^-408。

```bash
node tests/degeneracy.js evidence/v2/model.js
node tests/boundaries.js
python3 tests/reproduce.py /tmp/p02-v2-control
```

evidence/v2/model.js 及其 SHA256 摘要锁定中间版；evidence/v2/fixed.json 是该版本的六组结果。网页和 CLI 后续分别验证重复十进制、三行和七行案例。在窄屏缩短重复的预设标签；表格中低于 0.0001 的正/负值按科学记数法显示。

## V3 · 实际抽到的样本如何改变面板人数

参照 intraclass 已提供 D-study 外推，从现有的一张预算曲线进一步量化对观察样本的依赖。见 evidence/v3/hypothesis.md。为每个评分者做完整的留一方差分解，同时比较奇偶对象子集。对列删除，用每列之和、平方和、与行和的交叉项计算精确更新；诊断不必为每列重新扫描原矩阵。少于两级的子问题保留独立状态。输出包含目标、预算、剩余对象/评分者数、估计分量及两种阈值。完整表可从 UI 或 CLI 导出。屏幕较长时只展示前 12 个逐列删除结果及两种删行分析。

独立 Fraction 重拟合还发现对某些恰好达标点，V2 分量四舍五入后与 .8 的比较会多算一人。公开数据保留奇数行，旧估计 6/59，整数比较表明 5/58 时就分别达到 .8。V3 将目标的十进制记法化为分数，与精确方差分量交叉相乘得到最小人数。仅更改脱离达标边界的最后一位小数不会消除这项问题。

```bash
node sensitivity.js examples/published.csv 200 .8
python3 tests/sensitivity.py /tmp/p02-v3-experiment
python3 tests/reproduce.py /tmp/p02-v3-control
node tests/degeneracy.js
node tests/boundaries.js
python3 tests/browser.py /tmp/p02-v3-views
```

17 份矩阵在上限 2 和 200 下的 232 个诊断场景全部匹配独立 Fraction 完整重估。原有 19 组、228 行投影检查仍通过。已留档的 CSV 逐列比较了基线 2/10 和去评分者 1 至 4 后的 2/8、2/6、2/13、2/14；仅偶数对象为 25/80，第一列加 4 后为 2/26。对象拆分与输入行顺序相关。这个例题的敏感范围仅说明模型在这些删减配置上的变化；重排样本并重新分割可得到其他结果。重复抽样分布、置信区间和非平衡数据依然在范围外。

Chromium 在 1280×900 和 390×844 实际提交 .9 后得到 4/23，再提交 .8 和 200、展开诊断、下载 CSV。两份浏览器导出的字节都与 CLI 留档吻合，错误输入恢复、三种重复矩阵的状态及仅两评分者的不可重估情形通过。已查看 evidence/v3/desktop-sensitivity.png 和 mobile-sensitivity.png，两个屏宽都显示完整七行与导出按钮。evidence/v3/desktop.png 与 mobile.png 为同次运行的主操作视图。

## V4 · 局部不可估计时保留其他诊断

复核者提供的 examples/mixed-scale.csv 整体跨度为 6；保留奇数对象后的跨度为 2e-101，低于本工具声明的非零跨度下限。V3 从 sensitivity.js 返回非零退出码，输出 0 字节，旧错误文本保存为 evidence/v4/v3-error.txt。V4 将不可表示的数值结果和子样本量级错误捕获在各自的诊断行。在逐列删除时也检查删除后的实际跨度。完整输入本身含有的错误仍会交由操作者修正。其他程序错误不会被当作样本量级错误处理。

```bash
node sensitivity.js examples/mixed-scale.csv 200 .8
node tests/boundaries.js
python3 tests/browser.py /tmp/rater-budget-v4-views
```

CLI 导出保留 6 项；完整表为 1/1，三个删列诊断依次为 1/1、2/2、1/1，奇数行给出明确原因，偶数行为 1/3。每个可估计分量和人数均与单独完整重拟合一致。新增的删列后才失去足够跨度的案例也仅将该行标记为超出数值范围。有此状态的 CSV 末尾附加 reason 字段；常规 CSV 保持原有列和内容。原数值实验中 232 个样本诊断、228 个面板行及全部退化例仍通过。

1280×900 与 390×844 浏览器实测均读取六行、单独标出奇数行、下载成功。evidence/v4/ 中两份浏览器 CSV 与 CLI 输出逐字节相同。同目录保存并查看了两张 mixed-scale 截图，窄屏可读到完整原因与后续偶数行。

## V5 · 按原输入判定阈值

复核者在 CLI 发现，0.8 和 0.80000000000000001 在解析时变成同一 binary64。以冻结 V4 的 CLI 重跑，二者都报告绝对分所需 2 人，详见 evidence/v5/v4-before.json。现保留命令行、网页和诊断导出的原始十进制数值：直接解析为整数分子、十进制幂次分母，统一由精确交叉乘法判断达标。JSON 单列 targetDecimal 用于精确复现，兼容的 target 仅为近似图形坐标。

```bash
node cli.js examples/additive.csv 4 0.80000000000000001
node sensitivity.js examples/additive.csv 4 0.8
python3 tests/target_literals.py
python3 tests/browser.py /tmp/rater-budget-v5-views
```

以手算 Φ(2)=4/5 为基准，CLI 与敏感度 CSV 在 0.8、8E-1、.8000、0.79999999999999999 处均给出 2 人，在 0.80000000000000001 处给出 3 人。合法目标超出实现支持的字符数或指数范围时显式拒绝。原有 232 个敏感度诊断、228 行投影及退化、局部失败检查继续通过。

1280×900 与 390×844 两个浏览器视口均实际输入这两个阈值、读取 2 人与 3 人、展开敏感度表并下载 CSV。CSV 的 target 字段与显示文本都保留精确数值。已查看两张 evidence/v5/*-target.png；同目录记录两种目标的浏览器下载以及旧/新 CLI 输出。

## V6 · 导出的精确目标可原样回填

V5 对合法目标 1e-255、1e-400 导出的完整小数长 257、402 字符，两者均被自身 256 字符输入限制拒绝。旧错误与长度保存在 evidence/v6/v5-before.json。V6 将普通小数的输出长度限制为 256；超长时保留已经通过验证的原字面，因此每一分支输出都满足输入长度、指数和语法条件，且表示同一精确分数。数值比较仍使用原始整数分子和分母。

```bash
python3 tests/target_roundtrip.py
python3 tests/target_literals.py
python3 tests/browser.py /tmp/rater-budget-v6-views
```

11 组用例同时覆盖 JSON、CSV 两个公开入口，使用 Python Decimal 核对值并重放整个诊断。测试覆盖阈值两侧、1e-254/1e-255 的格式分界、1e-400、等价的 0.1e-399、256 字符的合法尾数及“尾数与指数结合后有效指数小于 −400”的情况。所有导出不超过 256 字符，回填后各行数值、阈值状态、人数及导出文本完全一致。完整记录见 evidence/v6/roundtrip.json。

1280×900、390×844 的网页分别用四个代表性目标实操提交、下载、读回 CSV 字段、重新提交；两类人数及 CSV 值一致，页面无横向溢出。已查看 evidence/v6/ 两张 roundtrip 截图。原有 232 个诊断、228 行投影、V5 精确阈值、退化矩阵和异常子样本回归均通过。
