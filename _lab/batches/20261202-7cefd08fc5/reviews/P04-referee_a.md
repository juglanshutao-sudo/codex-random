# P04 · 移除调查笔记本

独立评审 /root/referee_a，2026-12-02。研究职责为问题、已有工作和适用范围。基线 b0bda388，操作目录 /tmp/7ce-freeze/v1/P04。

## 外部证据与复算

FSA 的 Moran 示例明确在同一序列 [77,50,37] 输出连续 N=237.596544、p=.3223336、似然区间 194.7–370.9，并提醒搜索上限过低会漏掉最优值。FSA 的另一方法 Burnham 在此例碰巧也给整数 238 和 p=.3215686，其置信区间为 171.33–304.67，不能据相同点估计断言区间也一致。USGS 教程讨论封闭总体；Moran 模型还需共同、恒定的检测概率、等努力和个体被移除。项目给离散支持集作描述性解释符合范围。[FSA 方法和数值](https://fishr-core-team.github.io/FSA/reference/removal.html) [USGS 封闭总体教程](https://www.usgs.gov/publications/capture-recapture-and-removal-methods-sampling-closed-populations)

`PYTHONDONTWRITEBYTECODE=1 python experiments/reproduce.py /tmp/7ce-refa-p04` 报告 8 例、800 个逐点对照，最大绝对概率差 3.05e-16；外部样例整数 N=238、p=.32156862745、支持 195–370。

## 可观察的解释错误

在本地服务打开 index.html，将 Catch by pass 改为 3,5,12、cap=100，提交并展开方法。app.js 将原始序列填到 “Fitted catches” 行。用以下命令检验其科学含义。

```sh
node - <<'JS'
const {fit}=require('./model');
const a=fit([3,5,12],100),{n,p}=a.best;
console.log(n,p,a.counts.map((_,i)=>n*p*(1-p)**i));
const b=fit([12,5,3],100),c=fit([13,3,4],100);
console.log(b.best.n,c.best.n,b.ranges,c.ranges,
  Math.max(...b.profile.map((v,i)=>Math.abs(v.deviance-c.profile[i].deviance))));
JS
```

第一例 n=100、p=.06920415，模型下三轮的无条件期望数分别为 6.9204、6.4415、5.9957；标签下的 3、5、12 是观测数。建议将标签改为 Observed catches。若增加一条模型预测，须说明是无条件期望还是条件于实际前轮捕获数。复验时查看方法展开区，尤其是递增观测输入。

第二例的两份序列虽不同，但总数均为 20，按从 0 起的轮次加权之和均为 11。丰度相关的对数似然项同形，两者只差与 N 无关的组合数常量。两份离差曲线最大差 7.11e-15，同得 N=21、支持 20–35。因此出现下降趋势及一个内部最大值不足以诊断恒定检测率，这也是对“顺序重要”叙述的具体补充。上限受限的结果及条件支持范围已在基线适当说明。

## 冻结版最终复验 · 2026-12-03

提交 8ecddcb2，工作目录 /tmp/7ce-freeze/v3/P04。先看桌面拟合和手机低捕获率截图，再运行 `python -B experiments/browser.py /tmp/refa-v3-p04-views`。双视口均展开方法并确认 Observed catches: 3, 5, 12；手机显示极小概率 0.00133%，远尾支持、排除、未定与全零的提示通过实操。

`python -B experiments/reproduce.py /tmp/refa-v3-p04-base` 的 800 个逐点独立概率比较最大差 3.05e-16，FSA 仍为整数 238，支持 195–370。`python -B experiments/tail.py /tmp/refa-v3-p04-tail` 完成 21 个 Decimal 极限比较，N=10¹² 最大差 2.269e-9；192 组 94,048 个样本候选均在给定上界内。独立重跑 [12,5,3] 与 [13,3,4]，所得远尾均排除，离差范围同为 [8.8058588990,8.8058588990]，最大逐点离差漂移 7.11e-15。再给 [99,98]、[19,3,7,0]、[0,0,0,1] 在最小上限与 3000 拟合，用后一次的实测域外峰检查第一次的未扫描上界，均未越界；第一组从未定变为支持。

**最终判定：通过。** 误标观测值的问题关闭，README 已说明相对剖面无法单独检验检测率恒定。远尾判定证实支持/排除充分大丰度，仍未定位具体起始整数，也未校准覆盖率。
