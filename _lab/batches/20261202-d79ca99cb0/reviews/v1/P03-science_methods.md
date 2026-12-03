# P03 问题与已有工作独立评审

## 三图盲审（查看任何源码与说明之前记录）

桌面默认图能用虚线、空心点和斜纹清楚区分理想潮位、实测与缺口，第二个峰落在无点的斜纹区，而第一个峰旁有测点及估峰标记。读者可理解局部法漏掉哪一个峰。手机断点仍保留图与观测控件，但 390 像素视图第一屏看不到方法或“未辨出双峰”，难以从第一屏同时核对结论。模型失配图将“真值 · 未达双峰门槛”与“辨出双峰”同时展示；未说明“辨出”也用于模型误判，容易把一次假阳性读成成功恢复。模型曲线与菱形同为橙色，图例仅解释菱形。两种视图分别使用峰顶与整周期缩放，直接看两图不能比较峰鞍的垂直距离。

## 基线与方法参照

评审人 science_methods，仅负责研究问题、对照与统计结论。批次 20261202-d79ca99cb0，基线 97116dd09eede742da78bb6a97c09d23a8f444c8，tide-crest--d79ca99cb0--p03。Byrne 等对 Port Ellen 的分析区分最佳相位和有相位差的高频分潮，实测中六分日分量常占主导；本项目以特殊相位和已知 M₂、M₄ 构造解析真值；30 分钟和 15 毫米是本实验定义的辨别阈值。用同一基函数拟合平稳合成真值会得到很低误差，只有失配组能检验该假设离开真值后的预测。[原论文](https://os.copernicus.org/articles/13/599/2017/)

## 命令与实测

在项目目录运行 `node experiment.cjs /tmp/d79-reviews/methods/rep03`，对 trials.csv、summary.json 和 evidence 中同名文件逐字节比较均一致。改进 19.4444 个百分点，时间 MAE 降低 98.2583%，预设联合条件未过。144 个周期出自 48 条各含三评分周期的记录，百分比描述此固定网格。

独立证伪试验取 b=0.18、45 分钟采样、120 分钟缺口、种子 13，只在缺口内部加一个光滑紧支撑的 0.35 m 脉冲。97 个测点的新增扰动全为零，两个物理真值在峰顶区域却分别只有单峰和满足门槛的双峰：新峰及低谷相对中心为 92.87 与 60.99 分钟，原主峰约 0 分钟，两峰中较低者至低谷相差 41.6 mm。M₂+M₄ 在完全相同的输入上都判断单峰。缺测区的峰数不能只凭此处的观测认证。

## 发现、影响与复验

1. 按项目目前的 50 分钟配对，gapHits 判断真值是否在缺口，未检查对应估计位置。枚举全部幅比、同一 4 个种子、三种间隔、有缺口且无扰动时，采样点有 1 个、局部二次有 2 个、单分潮有 3 个“命中”实际都位于缺口外。双分潮平稳组 35 次与扰动组 36 次则都在缺口内。故正文“48 中 36”在复算中成立，但现字段无法作为所有方法“确实在缺口内恢复”的通用计数。建议分别命名“匹配缺口内真值”和“真值与预测都在缺口”，并用一个跨界匹配做复验。
2. off-model 截图将假阳性表述为“辨出双峰”。建议同时显示真值和模型的四格判定（正确报双、误报、漏报、正确报单），并用截图所示设置核验第三周期确为误报。读者仅凭现有配对 MAE 不能判断缺口中的峰是实测还是模型推断，紧支撑实验直接展示原因。

## 独立探针

在项目目录以 Node.js 执行以下代码。

```javascript
const M=require(process.cwd()+'/model.js');const p={...M.defaults,b:.18,cadence:45,gap:120,seed:13,anomaly:false}, r=M.run(p);
const f=t=>M.sea(t,p);
const bump=t=>{const x=(t-3*M.T-100)/42;return Math.abs(x)<1 ? .35*Math.exp(1-1/(1-x*x)) : 0};
const fn=t=>f(t)+bump(t);
const events=fn=>M.turns(M.dense(fn,2.6*M.T,3.4*M.T,.1),true);
console.log('identical observed rows',r.rows.length,'maximum observable difference',Math.max(...r.rows.map(s=>Math.abs(bump(s.t)))),'true class',M.hasDouble(events(f),3),M.hasDouble(events(fn),3),'fitted class',M.hasDouble(r.methods.m4.events,3),'new truth local extrema',events(fn).map(z=>[z.kind,+(z.t-3*M.T).toFixed(2),+z.h.toFixed(4)]));
let tally={};for(const b of [.18,.26,.32,.40])for(const cadence of [15,45,75])for(const seed of [2,7,13,29])for(const anomaly of [false,true]){const z=M.run({b,cadence,seed,gap:120,anomaly});for(const [id,m] of Object.entries(z.methods)){const key=[id,anomaly].join('/');let a=tally[key]??=[0,0,0];for(const pair of m.score.pairs){if(M.inGap(pair.truth.t,z.p)){a[0]++;if(M.inGap(pair.pred.t,z.p))a[1]++;else a[2]++}}}}
console.log('truth inside matched, both inside, estimate outside',tally)
```
