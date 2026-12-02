# P03 · Zone plate focus · 复现与反例

referee_c，第三独立科研评审。冻结提交 9b920a28。在 /tmp/7ce-freeze/v1/P03 的临时副本执行。常规验证与独立全开放孔径基准支持轴上计算。弱光时的扫描分类有反例。

`node tests/limits.mjs` 通过 9 项非法设置、全暗、远场与最大扫描。运行 `python study/reproduce.py /tmp/refc7/p03results` 后 10 组扫描、3 组复积分对照，分量最大绝对误差 9.04e-08；重生成 scans.csv、quadrature.csv、summary.json 与冻结文件逐字节一致。

额外对照采用所有区域全开，复数振幅连续消去内部边界，强度独立闭式为 4sin²(πmq/2)。在 1、3、16、65、128 区，四波长及 53 个平面共 1060 个点，最大绝对强度误差 3.96572e-12。

```sh
node --input-type=module <<'JS'
import {run} from './optics.mjs';
let count=0,err=0;
for(const m of [1,3,16,65,128])for(const nm of [400,532,665,980]){
  const s={designNm:532,probeNm:nm,focalMm:99,probeMm:71,startMm:40,endMm:170,points:53,mask:'1'.repeat(m)};
  for(const p of run(s).samples){const q=(532/nm)*(99/p.zMm);
    err=Math.max(err,Math.abs(4*Math.sin(Math.PI*m*q/2)**2-p.intensity));count++;}
} console.log(count,err);
const r=run({designNm:532,probeNm:532,focalMm:100,probeMm:50,startMm:50,endMm:50.000005,points:3,mask:'1'});
console.log(r.samples.map(p=>p.intensity),r.flat,r.brightest);
JS
```

反例的三个强度为 0、9.8696034342e-14、3.94784097997e-13，符合单环理论式，计算值精确单调递增。程序仍返回 flat=true 和 brightest=[]，导致学生找不到真实的边界最高点。阈值使用相对于至少 1 单位入射强度的固定绝对下限。若保留仪器式的近似平坦概念，需明示分辨阈值，同时保留数值最高点；如采用相对于扫描自身量级的比较，复验严格全暗、多个等高极值与该弱光对照。
