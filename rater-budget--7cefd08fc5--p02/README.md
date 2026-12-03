# Rater Budget · 评分面板人数实验

同一批评分者给所有对象打分时，按分数排序和使用分数绝对值会给出不同的人数需求。把一个对象 × 评分者矩阵粘入输入框，设置目标系数和人数上限，比较达到目标的最小整数人数。默认是 Shrout 与 Fleiss 的六对象、四评分者算例。目标 0.80 时，模型估计排序需要 2 人，绝对分需要 10 人。

## V6 运行、演示与复验

在本项目目录执行。浏览器展开 **Sample sensitivity**，可逐一查看去掉某个已观察评分者、保留奇数或偶数对象行后的最小未来人数，并下载所有方案为 CSV。默认样例建议把人数上限改为 200、目标设为 0.8，以显示下表所有阈值。

```bash
python3 -m http.server 8022 --bind 127.0.0.1
# 网页 http://127.0.0.1:8022/
# 以下命令可在另一个终端运行
node sensitivity.js examples/published.csv 200 .8
node sensitivity.js examples/mixed-scale.csv 200 .8
python3 tests/sensitivity.py /tmp/rater-budget-v3-independent
node tests/degeneracy.js
python3 tests/target_literals.py
python3 tests/target_roundtrip.py
python3 tests/reproduce.py /tmp/rater-budget-main-independent
node tests/boundaries.js
python3 tests/browser.py /tmp/rater-budget-final-views
```

目标按输入的十进制数值与精确方差比比较。对于 [additive.csv](examples/additive.csv)，两人时 Φ 恰为 4/5。目标 `0.8` 需要 2 人，目标 `0.80000000000000001` 则需要 3 人。CLI 与网页接受小数和科学记数形式，目标范围为开区间 (0, 1)，最多 256 个字符，十进制指数绝对值至多 400。JSON 的 `targetDecimal` 和 CSV 的 `target` 保存用于判定的精确十进制值。若展开成普通小数会超过 256 字符，导出保留已经验证过的原输入写法。因此 `1e-400` 等极小目标也可从 JSON 或 CSV 原样回填，重复计算相同。JSON 数值字段 `target` 供图形位置与已有程序近似读取；极小值在该近似字段可能下溢为零。调用 JavaScript API 时需传入字符串才能保留超出 Number 精度的目标。[实测记录](evidence/v5/precise-targets.json)

输入 [mixed-scale.csv](examples/mixed-scale.csv) 可观察部分子样本超出量级限制时的结果。完整研究及其余四项诊断仍可计算；奇数对象行的跨度只有 2e-101，该行以 Outside numeric range 标记，CSV 的 reason 列给出具体限制。对于原始输入本身无效的情况，仍会提示修正数据。[导出样例](evidence/v4/mixed-scale.csv)

|同为目标 0.80|排序所需人数|绝对分所需人数|
|---|---:|---:|
|完整的 6 × 4 样例|2|10|
|去掉评分者 4|2|14|
|仅第 1、3、5 个对象|5|58|
|仅第 2、4、6 个对象|25|80|
|将评分者 1 的全部分数加 4（实验扰动）|2|26|

原始研究结果只报告 2/10。留一评分者后的排序需求均为 2 人，绝对分需求在 6 至 14 人间变化。删行反映对象分数分布的变化，不能作为抽样置信区间。图表使用非负方差；人数采用输入目标的十进制值在精确分量上判断是否达标。V2 起保留浮点输入表示的真实微小差异，并把完全重复行的排序系数标为无定义。[完整场景 CSV](evidence/v3/published-sensitivity.csv) · [独立实验](evidence/v3/experiment/summary.json) · [桌面](evidence/v3/desktop-sensitivity.png) · [窄屏](evidence/v3/mobile-sensitivity.png)

## 体验与复现

在本项目目录运行下列命令。网页只用本地静态文件，带联网限制的浏览器可以用回环服务器打开。

```bash
python3 -m http.server 8022 --bind 127.0.0.1
# 在浏览器打开 http://127.0.0.1:8022/
```

选择 Published 样例，输入 24 人上限、0.9 目标，然后按 Run study。两项读数为 4 和 23。打开 Variance audit 查看来源、自由度、平方和、均方、原始及截断分量；Panel estimates 给出每个整数人数的系数及误差方差。选择 Crossed disagreement 可以查看两个负矩估计以及保留在表中的原值。错误输入会指出问题，修复后可重新运行。

```bash
node cli.js examples/published.csv 12 .8
python3 v0/probe.py
node tests/boundaries.js
python3 tests/reproduce.py /tmp/rater-budget-reproduction
# 可选界面验证，需 Python playwright 和系统 chromium
python3 tests/browser.py /tmp/rater-budget-views
```

算法和浏览器演示零第三方依赖；CLI 验证环境 Node 24，独立复现使用 Python 3 标准库，无需下载数据。复现命令在指定目录生成每个输入矩阵、逐配置的 comparison.csv 和 summary.json。桌面与窄屏实操后截屏在 [desktop.png](evidence/desktop.png) 与 [mobile.png](evidence/mobile.png)。

## 计算与解释

每行一个对象，每列为同一个评分者；允许带小数的逗号、制表符或空格分隔纯数值，无表头。平衡完整设计，每格一次评分，至少 2×2、最多 100,000 格。人数组合 1–200，目标严格介于 0 与 1 之间。输入幅值最多 1e100，非零跨度至少 1e-100。排序误差与个人偏严偏松的误差须分别计量。若 n 个对象、r 个评分者，估计如下。

|分量|原始矩估计|
|---|---|
|对象 P|(MS_subject − MS_residual)/r|
|评分者 R|(MS_rater − MS_residual)/n|
|交互及误差 E|MS_residual|

保留原始值，另对每个分量取 max(0, 值) 用于投影。在 k 位未来独立评分者下，G=P/(P+E/k)，Φ=P/(P+(R+E)/k)。如分母为零，结果为 Undefined；P=0 且误差为正时系数为零；其他未越过目标的情况区分当前预算不足与目标不可达到。原始负估计反映有限样本的不确定性。截断可能改变估计，不构成区间估计。

## 实验、参照与界限

[先验假设与副本核验](evidence/preregistration.md)列出反驳阈值和对照。用同一份矩阵的单人一致性按 Spearman–Brown 外推作为基线。公开样例在 k=4 时，基线和 G 都是 0.90932，Φ 是 0.62005。基线用于绝对分会高估 0.28926。评分者方差为零时两种系数重合。该基线与相对系数在模型中代数等价，不能作为新样本预测能力的独立证据。实际可靠性取决于对象与评分者的抽样。模型不适用缺格、嵌套、固定专家团、互相商量评分及多任务设计。每格只有一次评分，交互与随机打分误差无法分别估计。

- Brennan 的 CASMA 报告给出完整设计中相对与绝对误差的归属和人数缩放。这里专门处理一项随机评分者侧面。[原报告](https://education.uiowa.edu/sites/education.uiowa.edu/files/2026-04/casma-research-report-1-archived.pdf)
- GENOVA 已支持平衡设计的一般 G、D 研究。本工具聚焦让研究人员粘贴小表并对照两种人数需求，公开负估计、基线、输入和可复现证据。[Iowa CASMA 软件说明](https://education.uiowa.edu/casma/computer-programs)
- Shrout & Fleiss (1979) 的表 2、4 提供公开数值例题与已报道结果，Girard 的 intraclass 包将这份数据独立复算至三位小数，也提供 D-study 人数外推。本项目在浏览器中联动原始矩阵、负估计审计和样本删减诊断。我们仅录入数值作为基准，不分发论文或外部软件。[原论文](https://pubmed.ncbi.nlm.nih.gov/18839484/) [独立基准](https://jmgirard.github.io/intraclass/reference/ratings.html) [已有 D-study 功能](https://jmgirard.github.io/intraclass/articles/d-studies-and-replicates.html)

页面、图形、实现及其他合成矩阵为项目原创。采用系统字体回退，没有打包第三方字体。操作设计与四种取舍见[设计记录](evidence/design.md)。[阶段记录](STAGES.md)跟踪可运行版本、结果与剩余问题。

[独立评审和终验记录](REVIEW.md)
