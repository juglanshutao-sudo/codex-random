# P02 · 评分面板人数实验

独立评审 /root/referee_a，2026-12-02。研究职责为问题、已有工作和适用范围。基线 22a79a0d，操作目录 /tmp/7ce-freeze/v1/P02。

## 原问题与参照

Brennan 的表 2 给单随机侧面 D 研究的绝对误差 (R+E)/k、相对误差 E/k 以及 Φ、G 的分母。每格仅一次评分时，人×评分者交互和独立打分误差无法分离。Girard 的 6×4 样例公布一人/四人的一致性 .715/.909、绝对一致 .290/.620。其 d_study 也已经能按人数外推，故该项目的独特贡献可落在浏览器操作、可审计方差和预算比较。将同一组未来评分者分配给每个对象是 G 的解释前提。[Brennan 表 2](https://education.uiowa.edu/sites/education.uiowa.edu/files/2026-04/casma-research-report-1-archived.pdf) [Girard 基准](https://jmgirard.github.io/intraclass/reference/ratings.html) [已有 D-study 实现](https://jmgirard.github.io/intraclass/articles/d-studies-and-replicates.html)

`python tests/reproduce.py /tmp/7ce-refa-p02` 实算 19 组、228 行，原样例 G(4)=0.90931554、Φ(4)=0.62005055、0.8 阈值对应 2/10 人，吻合外部结果。Spearman–Brown 外推与 G 代数等价；它验证误用一致性会高估绝对可靠性，不能独立证明推广准确度。

## 阻断性反例与样本敏感度

```sh
node - <<'JS'
const {study,parseMatrix}=require('./model'), fs=require('fs');
const a=parseMatrix(fs.readFileSync('examples/published.csv','utf8'));
for(const x of [Array.from({length:7},()=>[0,.1,.2]),a,a.filter((_,i)=>i%2===1),a.map(r=>r.slice(0,3)),a.map(r=>r.map((v,i)=>v+(i===0?4:0)))]) {
 const r=study(x,200,.8); console.log(r.raw,r.curve[0],r.crossings);
}
JS
```

七个完全相同的对象评分行使对象效应、交互、残差精确为零，不论这些小数如何用二进制存储。程序却给对象 1.498e-34、残差 2.247e-34、G(1)=0.4，声称 6 人能达到 .8。应为 G 无定义、Φ=0，绝对目标不可达。三行相同 [0,.1,.2] 时甚至返回另一类别 unreachable。这里的浮点噪声会改变资源配置决定。

**复验要求** 用三行及七行完全重复十进制数据、等列的转置、真实但微小的行差分别验证。真实小量不得因无量纲固定阈值而全部清零。

预案承诺删行/删评分者的样本敏感度，现有复算文件未包含此项。上述相同预算与目标下，保留第 2/4/6 行变为 25/80 人，去第四列变为 2/14 人，第一列整体加 4 后变为 2/26 人。这说明人数是对特定样本方差的条件估计。建议在可导出实验结果中收录预案所述敏感度。

## 冻结版最终复验 · 2026-12-03

提交 bda7c89d，工作目录 /tmp/7ce-freeze/v3/P02。先查看桌面及窄屏的敏感度表格截图，再运行 `python -B tests/browser.py /tmp/refa-v3-p02-views`。1280×900、390×844 都经实际输入重复小数行、展开敏感度和 CSV 下载。公开样本 0.9 目标显示 4/23 人；0.8 目标时导出的七个场景与留档一致。

`node tests/degeneracy.js` 复得七行重复 [0,.1,.2] 的对象分量和残差恰为 0，G 无定义，Φ=0 且不可达标。真实微小差别的对象分量 3.231e-27，则保留 G=1。`python -B tests/sensitivity.py /tmp/refa-v3-p02-sensitivity` 用精确有理数独立重拟合 17 份样本的 232 行，默认 2/10、删第四列 2/14、偶数行 25/80、第一列统一加四 2/26。`python -B tests/reproduce.py /tmp/refa-v3-p02-refit` 的 19 份样本共 228 行通过。

新功能补充边界可以下列程序复验。完整数据最大差为 6，满足输入条件。去列以及偶数行的合理结果会被奇数行跨度限制拦截。

```sh
node - <<'JS'
const m=require('./model');
const a=[[0,1e-101,0],[1,2,3],[2e-101,1e-101,0],[3,4,6]];
console.log(m.study(a,200,.8).crossings);
try { console.log(m.sensitivity(a,200,.8).rows.length) }
catch(e) { console.log(e.message) }
JS
```

实测前者 G/Φ 均为 1 人，后者报 “Rescale scores to a spread of at least 1e-100.”。奇数子样本确实低于规定范围，但这会中止所有场景、取消整张 CSV。建议分别记录单个场景不可计算的原因。**最终判定：初审的错误人数和缺少删样本实验均关闭；典型数据通过。极端跨度的新增敏感度报告仍有局部限制。** 原样本、完整研究和公开算例可正常使用。

## V4 追加复验 · 2026-12-03

提交 b8715679。独立按上轮四行原始数字重建 /tmp/refa-p02-v4-input.csv，在 /tmp/7ce-freeze/v4/P02 执行 `node sensitivity.js /tmp/refa-p02-v4-input.csv 200 .8`。六个场景都保留，奇数行的两个判定为 outside numeric range，人数留空，reason 明确指出跨度下限 1e-100。其余五行分别切出各自的独立输入，逐份经 `node cli.js 输入.csv 200 .8` 重算，G/Φ 人数逐项相同：完整样本 1/1，去评分者 1 为 1/1，去评分者 2 为 2/2，去评分者 3 为 1/1，偶数行为 1/3。单独对奇数行作完整研究，仍会拒绝不合范围的输入。原敏感度协议的 17 份样本、232 行检查也全部通过（`python -B tests/sensitivity.py /tmp/refa-v4-p02-sensitivity`）。

先查看冻结版两种视口的 mixed-scale 截图，再运行 `python -B tests/browser.py /tmp/refa-v4-p02-views`，在 1280×900 与 390×844 的 Chromium 实际提交、展开表格并下载。两个下载文件和独立 CLI 输出各有一个表头、六个场景，逐字节一致，SHA-256 均为 922411dcbc33a1a0bffb56e8b4fd5c046fb9c035f8e900da03863224a9cde2ca。

**V4 最终判定：通过。** V3 整表丢失的问题关闭。数值范围限制按子样本逐行呈现，其他可计算结果在界面和 CSV 均保留。

## V5 最终增量复核 · 2026-12-03

提交 86b3fc60，冻结目录 /tmp/7ce-freeze/v5/P02。对加性样本用 Python Fraction 独立枚举 k=1…200 并比较 Φ(k)=2k/(2k+1)。CLI JSON 的 targetDecimal、敏感度 CSV 的 target 与输入有理值逐项相等。目标略低于 4/5 及恰为 4/5 均需 2 人，0.80000000000000001 和等价科学记数法 80000000000000001e-17 均需 3 人；1e-400 需 1 人，小数点后 120 个 9 超出 200 人预算。另运行 `python -B tests/target_literals.py` 和 `node tests/boundaries.js`，十进制边界及场景隔离检查均通过。

同一公开矩阵经 `node cli.js examples/published.csv 200 .8` 仍给 G/Φ 最少 2/10 人、四人系数 0.90931554/0.62005055。`node sensitivity.js examples/mixed-scale.csv 200 .8` 的六个场景仍只标奇数行为超界；其他五项 G/Φ 人数依次为 1/1、1/1、2/2、1/1、1/3。看过最终两张阈值截图后，运行 `python -B tests/browser.py /tmp/refa-v5-p02-views`，独立重开桌面和手机共四份下载，目标 0.8 对应 2、0.80000000000000001 对应 3，保存的十进制目标完整。

**V5 最终判定：通过。** 新阈值边界、公开基准及混合尺度隔离均获复验。JavaScript API 调用端如需保留长十进制，请按 README 传字符串。

## V6 导出回填复核 · 2026-12-03

受检最终提交 a4618eae，目录 /tmp/7ce-freeze/v6/P02。独立将八个目标分别传给 `node cli.js examples/additive.csv 200 TARGET` 和 `node sensitivity.js examples/additive.csv 200 TARGET`，用 Python Fraction 比较原输入、JSON 的 targetDecimal、CSV 的 target，再将两种导出文本互换回填 CLI。八组的精确值、人数与重复导出均一致。1e-254 展开后恰好 256 字符，1e-255、1e-400 均保留 6 字符，0.1e-399 与 1e-400 数值相等；另验满 256 字符且有效指数小于 −400 的合法输入，以及 +1234000e-399。这六个小目标的绝对分都需 1 人，0.8 和 0.80000000000000001 仍分别需 2、3 人。

公开样例 0.8 仍需 G/Φ 2/10 人，Φ(4)=0.62005055。混合尺度导出的六行中只有奇数行保留超界标记，其他五项维持 1/1、1/1、2/2、1/1、1/3。查看 V6 双视口截图并运行 `python -B tests/browser.py /tmp/refa-v6-p02-views`，桌面与手机 Chromium 均通过实际下载、回填极小目标及重算的断言。

**V6 最终判定：通过。** 导出的精确十进制文本可在声明的长度与指数范围内重复输入，未发现研究结论回归。
