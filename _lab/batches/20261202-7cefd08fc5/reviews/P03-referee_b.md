# P03 独立方法与界面评审

审阅基线 `9b920a28`，研究评审 B。截图观察先于源码审阅。V1 的近轴实验与所列数据通过复核。

## 界面盲审与实操

桌面和手机均显示 16 区中 7 区透光、探测强度比 196、对准及最高采样点为 80 mm。对照 Odd 与按钮状态可以看出第 5 环被关。两张截图都停在修改后，所以无需猜测初始值的做法是实际切换 Odd。命令 `python tests/browser.py /tmp/zone-ref-b` 实测 1320、390 像素宽度，可由键盘关第 5 环，读数 256→196；改为 665 nm、80 mm 仍为 196；全遮挡后平坦，非法范围可修复，导出的 201 个采样值另有表头。将前后读数并排显示可降低反复实验时的记忆负担。

## 方法与独立复核

计算对应固定物理环界的单色轴上标量 Fresnel 传播。逐环积分可写为两个端点复指数之差；程序用中点相位乘弦长的等价形式。折叠公共载波后比较复振幅，避免只比强度而漏掉相位符号错。对准面只由波长比决定，它和给定掩膜的扫描亮度最大值各自显示。阈值警告是模型误差及欠采样诊断，工程范围仍限近轴单点辐照度。

`node tests/limits.mjs` 通过 9 项非法参数及全暗、远场弱振幅、最大扫描。命令 `python study/reproduce.py /tmp/zone-check-b` 对 10 次扫描与 3 次数值积分的分量最大偏差 9.04e−8。另以复指数端点相减，与稳定弦长实现独立对照：环数为 1/8/31/128，探测波长 375/532/789 nm，探测面 73/100/149 mm。36 个条件的复振幅分量最大绝对差 3.63e−13，强度最大绝对差 2.45e−12。重跑以下命令。

```sh
node --input-type=module <<'JS'
import {run} from './optics.mjs'; import fs from 'node:fs';
const s=JSON.parse(fs.readFileSync('examples/odd16.json'));let E=0,J=0;
for(const n of [1,8,31,128])for(const w of [375,532,789])for(const z of [73,100,149]){
 const mask=Array.from({length:n},(_,i)=>(i*7+3)%11<5?'1':'0').join('');
 const q=s.designNm/w*s.focalMm/z;let x=0,y=0;
 for(let j=0;j<n;j++)if(mask[j]==='1'){
  x+=Math.cos(Math.PI*j*q)-Math.cos(Math.PI*(j+1)*q);
  y+=Math.sin(Math.PI*j*q)-Math.sin(Math.PI*(j+1)*q);
 }
 const p=run({...s,mask,probeNm:w,probeMm:z}).probe;
 E=Math.max(E,Math.abs(p.real-x),Math.abs(p.imag-y));
 J=Math.max(J,Math.abs(p.intensity-x*x-y*y));
}
console.log(E,J);
JS
```

本次未发现需要修正的 V1 数值结论。进一步检验高角度时，应单独比较使用准确光程和明确振幅因子的模型；外边缘相位误差不会直接给出整片的强度误差。

## 最终复验 · V3 · d4704e45

先读 V3 的普通、弱场和双模型截图。普通探测读数现带上次结果，弱场图可使用单独纵轴查看 3.95e−13 附近的变化，RS1 与 Fresnel 的曲线和图例可区分。实跑 `python tests/browser.py /tmp/7ce-b-final/ui3`。桌面与手机关闭第 5 环，当前值 196 保留前值 256；双模型 CSV 有表头和 201 行；弱信号能分辨 100.00001 mm 端点，双模型曲线可独立开关。**前后读数的记忆负担已改善。**

`node tests/review.mjs` 对弱单调、真平台、并列峰和探测面/参考面的相位误差逐项通过。`node tests/limits.mjs` 与 `python study/reproduce.py ../b-optic` 保留旧边界和十组 Fresnel 扫描。本报告旧 36 点复数端点对照在最终版结果相同，强度最大绝对差 2.45e−12。`python study/compare_models.py ../b-paired` 的 12 组匹配实验中，RS1 数值积分最大分量差 1.732e−10。默认探测面分别为 256 与 255.9898；高角度示例是 1024 与 87.35103，在相同掩膜、波长与观察位置比较。

另用 mpmath 70 位精度直接计算 B(j)=(z/R)exp[2πi(R−z)/λ]，对透光区取 B(j)−B(j+1)，避开实现中的弦长写法。R²=z²+j×532×10⁻⁶×10，环数取 3/19/64，零起算 j 满足 (5j+1) mod 7 < 4 时打开；探测波长 101/533/1949 nm，距离 0.11/17/1990 mm。对 `sphericalField(s,z)` 的 27 组比较，最大复分量差 2.19e−12，最大强度差 1.60e−11。无待修的数值或界面反例。RS1 比较检验薄片标量轴上模型，与实际厚度、矢量衍射和焦斑积分功率仍有区别。
