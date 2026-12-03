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

## 冻结版最终复验 · 2026-12-03

提交 f25c9c4e，工作目录 /tmp/7ce-freeze/v3/P01。先查看 V3 桌面、手机截图，图中选中五边窄相区，再运行 `python -B capture.py --out /tmp/refa-v3-p01-views`。1280×850 与 390×844 两个实际 Chromium 视口均完成滑尺、导入自定义晶族、无效输入恢复、七个事件和五边相区选择。

`node reviews-check.mjs` 的四种标签查询、72 个旋转矩形与 186 个正多边形通过。`python -B event-check.py --out /tmp/refa-v3-p01-event` 重现两格旧算法 2/7、新算法 7/7，独立 Qhull 事件最大误差 6.42e-14。`python -B reproduce.py --out /tmp/refa-v3-p01-geo` 的 100 组面积最大相对误差 1.78e-15。另从 examples/split.json 向每条 family 加空白，将查询参数分别设为两种拼法；两次完整 sweep 与原始 JSON 对象逐项相同，三个显示点族边长依次为 4.006、2.5005085、0。将所有方向旋转 75.123° 并反转行序，七个事件的最大漂移 6.66e-16。

**最终判定：通过。** 晶族标签归属错误已关闭。初审窄相区反例已纳入新旧算法对照。弱于数值容差的极近事件和真实材料模型仍按项目说明限定。
