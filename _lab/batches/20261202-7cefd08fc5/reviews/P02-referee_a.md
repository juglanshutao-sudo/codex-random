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
