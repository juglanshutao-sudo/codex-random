# P01 · 晶面消失在哪个能量比

独立评审 /root/referee_a，2026-12-02。研究职责为问题、已有工作和适用范围。基线 b0bda388，操作目录 /tmp/7ce-freeze/v1/P01。

## 文献和研究问题

Wang 等的 Fig. 2c 讨论三条切线及相反方向的边能，能量的自由度可使三角形平移而保持形状。若把每个支撑距离都加上 n·t，将任意可行点 x 改为 x+t 即给出一一对应，因此作者的平移检验具有几何依据。它只在平移后的能量仍被程序接受时可运行。WulffPack 作者说明用对偶多面体凸包求三维形状；SciPy 明确要求严格内点。正支撑能量让原点严格可行。此项目的可检验目标是给定离散能量后定位二维晶面出现与消失，不涉及从材料测量反推边能。[Wang 等原文](https://www.nature.com/articles/s43588-022-00347-5) [WulffPack](https://materialsmodeling.org/publications/2020-WulffPack-A-Python-package-for-Wulff-constructions/) [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.HalfspaceIntersection.html)

## 实际复算与反例

`python reproduce.py --out /tmp/7ce-refa-p01` 输出 55 个解析点、100 组随机样本。两个转变误差分别为 4.099e-11 和 3.541e-11，最大相对面积差 1.776e-15，最大平移边长误差 8.910e-16。这里验证的是指定分布和独立 Qhull 的一致性。

在该目录执行下列独立检查。

```sh
node --input-type=module - <<'JS'
import fs from 'node:fs';
import {sweep} from './model.mjs';
const rows=JSON.parse(fs.readFileSync('examples/square.json'));
rows.filter(r=>r.family==='Diagonal').forEach((r,i)=>r.energy+=i*.001);
for(const args of [[.5,1.7,2],[.70,.71,100],[1.409,1.415,100]])
  console.log(sweep(rows,'Diagonal',...args).brackets.map(k=>k.high.toFixed(9)));
const padded=rows.map(r=>({...r,family:' '+r.family+' '}));
console.log(sweep(padded,' Diagonal ',.5,1.7,2).points.map(p=>p.selectedLength));
JS
```

粗扫描仅找出 0.705343423 与 1.409983612。两个局部细扫另外找出 0.706047710、0.706753405、1.411390781、1.412800762、1.414213562。因此粗扫命中两个事件不能概括真实相区数。该限制在 README 已披露，以上反例可为下一阶段候选事件法提供验收输入。

**待修正** 带空白标签的扫描接受命令，却返回族长度 [0,0,0]；将查询参数改为规范名 Diagonal 又报 Unknown sweep family。CLI 的族归属会误导。建议在分组、缩放、累计前一致规范化；复验时两个输入拼法的边长、周长占比、转变与无空白基线一致，或拒绝无效名并说明原因。
