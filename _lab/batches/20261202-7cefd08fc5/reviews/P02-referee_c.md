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
