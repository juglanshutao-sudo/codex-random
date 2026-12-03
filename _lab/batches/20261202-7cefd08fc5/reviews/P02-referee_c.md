# P02 · Rater Budget · 复现与反例

referee_c，第三独立科研评审。冻结提交 22a79a0d。从 /tmp/7ce-freeze/v1/P02 复制到临时目录运行。公开样例与 ANOVA 实验重现；退化输入分类存在可影响决策的例外。

`node tests/boundaries.js` 与 `python tests/reproduce.py /tmp/refc7/p02results` 通过。19 份矩阵、228 行投影，目录中的 21 个文件逐字节与留档相同。公开 6×4 矩阵 k=4 时 G=0.9093155423770695、Φ=0.620050547598989，误用一致性基线的差为 0.28926499477808043。目标 0.8 的两种最低人数为 2 和 10。独立不变性复核将每份打分乘 11 再加 97，同时倒排对象和评分者，前 20 位人数所有 G、Φ 值的最大绝对差为 1.11e-16，预算结论相同。

```sh
node - <<'JS'
const fs=require('fs'),{parseMatrix,study}=require('./model');
const a=parseMatrix(fs.readFileSync('examples/published.csv','utf8'));
const b=a.slice().reverse().map(r=>r.slice().reverse().map(x=>11*x+97));
const x=study(a),y=study(b);
console.log(Math.max(...x.curve.flatMap((r,i)=>['relative','absolute'].map(k=>Math.abs(r[k]-y.curve[i][k])))),y.crossings);
const z=study(Array.from({length:3},()=>[0.1,0.2]));
console.log(z.raw,z.curve[0],z.crossings);
JS
```

三行完全相同的小数打分使对象和交互方差严格为零，只有评分者严厉程度不同。理论相对系数为 0/0，绝对系数为 0。实得 subject=0、rater=0.005000000000000002、residual=1.4444474582904269e-34，k=1 时两种系数都是 0，相对预算状态为 unreachable。该分类把不可定义误读为有效估值正好为零，违背预注册的 rater-only 条件。公开样例与理论对照的结论仍成立。

复验应使用原 CSV、增加重复行数与整数倍率转换，要求所有人数的 relative=null、相对状态 undefined，Φ=0，并用真实小幅对象差异的对照矩阵防止修正抹除可识别变异。

## 终审 · V4 b8715679

先看 evidence/v4/desktop-mixed-scale.png，随后运行 `python tests/browser.py /tmp/refc-final/P02-browser`，1280px 与 390px 界面都能诊断并导出分解表；导出的公开样例与 mixed-scale.csv 和冻结证据逐字节一致。含完全重复小数行的原反例重跑 `node tests/degeneracy.js`，三对象的残差为 0、G=null、相对预算 undefined、Φ=0；保留真实微小差异的对照给出非零分量。原退化问题关闭。

`node tests/boundaries.js`、`python tests/sensitivity.py /tmp/refc-final/out02` 与 `python tests/reproduce.py /tmp/refc-final/base02` 均通过。独立 Fraction 全重拟合核对 17 组、232 个诊断行，原研究 19 组、228 个投影值。公开示例保留 2/10、去评分者 4 为 2/14、偶数对象行 25/80、首列加 4 为 2/26。实际运行 `node sensitivity.js examples/mixed-scale.csv 200 .8`，完整样例 1/1，奇数行单独标记 outside numeric range，偶数行 1/3；其他诊断行保留。V4 的局部失败隔离通过。

保留一个输入精度说明问题。`node cli.js examples/additive.csv 10 0.80000000000000001`（也可用 `node sensitivity.js`）将输入目标显示和导出为 0.8，绝对分最低人数报 2。如果按原始十进制字面比较，Φ₂=4/5 小于目标，应报 3。程序先将文本转换为 JavaScript Number，随后以该数的最短十进制表示精确比较。此例超出 binary64 可区分的位数，不影响已实测预注册目标。README 应精确定义转换边界或保存原始目标字面。常规目标下科研结果和敏感性实验通过。

## 精确目标终审 · V5 86b3fc60

先查看 evidence/v5/desktop-target.png 和 mobile-target.png，随后在冻结副本重跑 `python tests/browser.py /tmp/refc-final/views02v5`。1280×900 及 390×844 均依次输入 0.8 和 0.80000000000000001，经 Run study、展开敏感性表、下载 CSV，主读数和完整样例诊断行分别为 2、3。重新用 csv.DictReader 读四份浏览器下载，target 字段分别保持两个精确值，Phi_min_panel 对应 2、3，四文件均与冻结 CSV 逐字节相同。

两条独立命令 `node cli.js examples/additive.csv 10 0.80000000000000001` 和 `node sensitivity.js examples/additive.csv 10 0.80000000000000001` 均给最低绝对评分者数 3；JSON targetDecimal 与 CSV target 保留原数值，兼容数值字段 target 如 README 所述近似为 0.8。额外按 Python Fraction 逐 k 直接比较 Φₖ=4/(4+2/k)：目标 0.8、0.79999999999999999 各为 2，8.0000000000000001E−1 为 3，1e−400 为 1，0 后接小数点与 80 个 9 的目标在 10 人预算以上。两个入口均与这些精确独立结果一致。两入口各测试五项非法值（负数、0、1、指数 −401、超 256 字符），10 次均拒绝。

重跑 `python tests/target_literals.py`、`node tests/boundaries.js`、`python tests/sensitivity.py /tmp/refc-final/out02v5`、`python tests/reproduce.py /tmp/refc-final/base02v5`，全部通过。V4 混合量级原例单独运行 sensitivity.js 后，奇数行仍只在该行报告 outside numeric range，完整行 1/1、偶数行 1/3；232 项诊断及 228 项原始人数投影重现。V4 终审指出的精确阈值问题已关闭；P02 本评审无待处理问题。API 外部调用者若已将原始目标截成 Number，原文本的更高精度无法恢复，README 已明确字符串使用方式。

## 导出目标复输终审 · V6 a4618eae

先看 evidence/v6/desktop-roundtrip.png、mobile-roundtrip.png，再从本次冻结副本运行 `python tests/browser.py /tmp/refc-final/views02v6`。1280×900 和 390×844 的浏览器均实操分别将 CSV 导出的精确目标再次填回，主表与敏感性表人数一致。对两份实际下载的 roundtrip.csv 逐字节比较冻结留档均相同，最终留档是 256 字符的输入（小数点、249 个零、1 和 e-400），精确值 10⁻⁶⁵⁰。两个下载的目标分别重送两个 CLI，各入口均接受、完整样例绝对人数仍为 1。

`python tests/target_roundtrip.py` 验证 11 个案例，`python tests/target_literals.py`、`node tests/boundaries.js`、`python tests/sensitivity.py /tmp/refc-final/sens06` 均通过，含混合量级子样本隔离与 232 个分组诊断。独立使用 `node cli.js examples/additive.csv 10 <t>` 和 `node sensitivity.js examples/additive.csv 10 <t>` 对 10 个目标同时产生 JSON、CSV，取各输出目标分别送回两个入口，共 40 次交叉重放。每次核实精确分数值、重放文本和决策，并以 Python Fraction 直接逐 k 比较 2k/(2k+1)。1e−254 展开至 256 字符；1e−255、1E−400 维持短记法；254 字符混合指数和 256 字符接近 1 的目标均复输成功。原 0.8 对应 2 人，0.80000000000000001 对应 3 人，上下邻近小数和等值科学记数形式均正确。V5 尚未覆盖的导出长度与指数复输边界已关闭；V6 此项通过，未发现待处理问题。
