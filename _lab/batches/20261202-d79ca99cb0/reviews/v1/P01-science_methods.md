# P01 · 问题与已有工作独立评审

评审人 science_methods，仅负责研究问题、对照与可支持的结论。批次 20261202-d79ca99cb0。基线 97116dd09eede742da78bb6a97c09d23a8f444c8，window-tape--d79ca99cb0--p01。本文为内审。

## 文献、假设与比较范围

阅读 Beaumont 等链接论文的作者摘要。其优化模型允许动态选择激活，并能保存单层输入或完整运算历史。这里限定永久段首及固定长度窗口，等距、成本分位、DP 在同一执行协议下比较，足以回答“只换切点能省下多少重放”，不能据此主张优于通用重算调度。验收文件预先规定两种异质链都应较等距节省至少 15%，因此一个反例即可否定其合取。[原论文](https://arxiv.org/abs/1911.13214)

## 命令、对照与实测

在项目目录执行 `node verify.cjs > /tmp/d79-reviews/methods/reproduced-p01.json`，再运行 `cmp evidence/v1.json /tmp/d79-reviews/methods/reproduced-p01.json`，退出 0。附录探针独立使用闭式计数：某级 i 在段 [a,b) 会重算 ceil((b−i−1)/W) 遍。对每种 64 级链枚举 C(63,3)=39,711 个四段计划，再和实际执行器报告的等距、分位、DP 次数比较。

|链|等距|分位|执行 DP|独立穷举最小|并列最小方案数|
|---|---:|---:|---:|---:|---:|
|原热区|684|764|416|416|2|
|原周期尖峰|354|356|312|312|1|
|仅第 64 级成本 128|144|328|144|144|35|
|热区整体右移 7 级，预测也移|684|669|409|409|2|

## 发现、影响与复验

默认节省 39.18% 与 11.86%，共同 15% 假设确实不满足。末级昂贵反例说明即便成本强烈异质，如果热量落在段末、从未重放的位置，同样没有节省。成本分位会为此把一处快照挪错，重放升至 328。可信结论限定为重放正弦次数及固定协议。若扩展读者说明，可加入末级尖峰作为辨别用例，并逐项复核最小值、并列数和最后一级等于零的重放次数。

## 独立探针

在项目目录以 Node.js 执行以下代码。

```javascript
const W=require(process.cwd()+'/engine.js');
for(const [kind,c] of [['cluster',W.profile('cluster')],['spikes',W.profile('spikes')],['end spike',Array.from({length:64},(_,i)=>i===63?128:1)],['translated cluster',W.shifted(W.profile('cluster'),7)]]){
function block(a,b){let z=0;for(let i=a;i<b;i++)z+=c[i]*Math.ceil((b-i-1)/4);return z}
const C=Array.from({length:64},(_,a)=>Array.from({length:65},(_,b)=>block(a,b)));
let min=Infinity,ties=0;for(let a=1;a<=61;a++)for(let b=a+1;b<=62;b++)for(let d=b+1;d<=63;d++){let v=C[0][a]+C[a][b]+C[b][d]+C[d][64];if(v<min){min=v;ties=0}if(v===min)ties++}
const costs=['even','quantile','optimal'].map(m=>W.execute(c,W.schedule(c,4,4,m),4).terms);
console.log(kind, JSON.stringify({min,ties,costs}));if(min!==costs[2])throw Error('minimum mismatch');
}
```
