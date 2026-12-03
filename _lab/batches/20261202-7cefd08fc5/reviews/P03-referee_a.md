# P03 · 菲涅耳波带片轴向实验

独立评审 /root/referee_a，2026-12-02。研究职责为问题、已有工作和适用范围。基线 9b920a28，操作目录 /tmp/7ce-freeze/v1/P03。

## 源据与问题

LBNL 第 4.4 节图 4-8 按半波光程定义区界，并给理想二元振幅片一级的积分效率约 10%。Tennessee 教材从有限共轭推导相邻区域近似等面积、反相。Cao 与 Jahns 的公开摘要从 Rayleigh–Sommerfeld 逐环推导复场，再用线性叠加分析聚焦。项目固定实体半径、比较掩膜与色散的轴上单点强度有明确科学对象。作者的中点积分与解析式共享近轴传播模型，彼此吻合仅检验替代算法。[LBNL](https://xdb.lbl.gov/Section4/Sec_4-4.html) [Tennessee 教材](https://labs.phys.utk.edu/mbreinig/phys421/modules/m9/zone.html) [Cao 与 Jahns 摘要](https://pubmed.ncbi.nlm.nih.gov/15078028/)

`python study/reproduce.py /tmp/7ce-refa-p03` 完成 10 组扫描、3 次积分交叉校验，最大分量误差 9.04e-8。额外将默认 16 区奇数透光的探测面设为 100、100/3、100/5 mm，三个轴上强度都为 256。这是轴上相干和的性质，不等于三个阶次收集到的总功率相等。

## 反例与复验

```sh
node --input-type=module - <<'JS'
import {run} from './optics.mjs'; import fs from 'node:fs';
const s=JSON.parse(fs.readFileSync('examples/odd16.json'));
const w=run({...s,mask:'11',startMm:100,endMm:100.00001,points:5});
console.log(w.flat,w.samples.map(v=>v.intensity),w.maxStepPhaseRad);
const x={...s,mask:'10'.repeat(64),designNm:100,probeNm:2000,focalMm:2,
         probeMm:100,startMm:100,endMm:101,points:5};
const a=run(x),b=run({...x,probeMm:a.reference.zMm});
console.log(a.reference.zMm,a.reference.intensity,a.edgePhaseErrorRad,b.edgePhaseErrorRad);
JS
```

**弱光扫描** 五点依次为 0、2.4674e-14、9.8696e-14、2.2207e-13、3.9478e-13，严格递增。步长相位 1.57e-7 rad，仍被归类 flat=true 并清空最高点。程序的绝对容差 1e-12 以入射强度为单位，并未证明这些差值处于数值误差之下。建议把显示精度与数据峰值分开，披露并校验相对/绝对容差用途。复验需恢复弱光单调序列的边界最大，并保留全暗、解析等强网格的平台行为。

**跨面诊断** 高数值孔径反例给对准面 0.1 mm、参考强度 16384，当前探测/扫描的边缘近似误差仅 2.574e-7 rad；把探测面移至该参考面得到 123.53 rad。原说明确实限定诊断在探测和扫描范围，前一个误差不能用来认可参考面强度。CLI 同时提供参考强度和诊断，建议另列参考面误差或逐项标注适用距离。未来用非近轴模型比较时，应保留同一实体孔径和共同传播载波约定。

## 冻结版最终复验 · 2026-12-03

提交 d4704e45，工作目录 /tmp/7ce-freeze/v3/P03。先查看球面传播桌面和弱场手机截图，再运行 `python -B tests/browser.py /tmp/refa-v3-p03-views`。1320×900、390×844 都在真实 Chromium 上完成键盘改掩膜、换色散、弱场最高点、拟合坐标轴、RS1 曲线开关和双模型 CSV 下载。

`node tests/review.mjs` 重跑同一弱场输入，flat=false，右边界 100.00001 mm 唯一最高，I=3.947840978e-13；全暗和真等强仍为平台，两处等高亮点也能并列。原跨面反例现在分别报告 2.57359e-7 rad 的扫描/探测误差与 123.52861 rad 的对准面误差。`python -B study/compare_models.py /tmp/refa-v3-p03-comp` 重算 12 组，RS1 复分量最大误差 1.732e-10；逐点文件和发布 CSV 用 diff 核对一致。将 examples/spherical32.json 的掩膜换为 1、8、32 个连续开放区，独立用圆孔两端解析式 1+(z/R)²−2(z/R)cos[2π(R−z)/λ] 校验，最大强度差 6.03e-14。原高角度对准面 Fresnel=16384，RS1=58.08632，诊断区别具有实质量级。

**最终判定：通过。** 初审的弱光峰值和对准面诊断两项均关闭。双模型的实验仍限于标量轴上场，未经实物测量，不能从单点强度推出焦斑总效率。
