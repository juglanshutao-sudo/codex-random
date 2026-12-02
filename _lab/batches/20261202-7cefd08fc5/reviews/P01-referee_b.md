# P01 独立方法与界面评审

审阅基线 `b0bda388`，研究评审 B。在读源码前分别查看 1280 与 390 像素宽的实图，之后复制冻结目录独立复跑。状态为等待一次 CLI 边界修复。

## 截图盲审与实操

桌面有 1.150×、8 条活动边，橙色对角边切去四角。手机有 1.550×、4 条活动边，此时只剩绿色正方形。选中族的周长占比曲线在约 1.414× 降至零，读者能回答哪一族消失以及何时消失。手机标尺和横轴文字偏小，读具体长度时更适合查看表格。实跑 `python capture.py --out /tmp/facet-ref-b`，Chromium 的两种宽度都完成键盘调整、错误输入保持原结果以及更换晶族后的恢复，无横向溢出。

## 方法与实测

几何审查确认每条约束在其切线坐标内提供上下界，面积由原点到各条有向支撑边的三角形求和。把任意旋转的矩形作为额外已知解，取 k=0…23，法线起始角 7.3k 度，每 90 度一条；四条支撑距交替为 A=(1+k/7)s、B=(2+k/13)s，s 取 1e−35、1、1e35。将 `shape(rows)` 面积与周长分别除以 4AB 和 4(A+B)，72 个矩形最大相对误差 4.44e−16。

命令 `node check.mjs` 通过解析面积、五个尺度与平行、重复及无界输入。命令 `python reproduce.py --out /tmp/facet-check-b` 检查 100 个合成输入、55 个解析点；两个转变误差分别为 4.10e−11、3.54e−11，Qhull 面积最大相对误差 1.78e−15。Wulff 半平面构造适合给定能量的平衡几何。随机检验覆盖所列分布；扫描网格仍可遗漏同一格内的事件，现有 README 已说明。

## 需修正：晶族名在扫描前后处理不一致

将以下命令从项目目录运行。形态输出规范化为 Diagonal，但同一族的扫描要么报未知族，要么以零长度随倍率变化。

```sh
node --input-type=module <<'JS'
import fs from 'node:fs';
import {shape,sweep} from './model.mjs';
const a=JSON.parse(fs.readFileSync('examples/square.json')).map(r=>
  r.family==='Diagonal'?{...r,family:' Diagonal '}:r);
console.log(shape(a).faces.map(f=>f.family));
for(const name of ['Diagonal',' Diagonal ']) {
  try {console.log(sweep(a,name,.9,1.1,2).points.map(p=>[p.area,p.selectedLength]));}
  catch(e){console.log(e.message);}
}
JS
```

实测前者报 Unknown sweep family；后者三行面积分别为 2.94233765、3.31370850、3.60507935，选中边长三行皆为 0。八边形在倍率 1 明显有四条对角边。浏览器编辑器会修剪空白，受影响入口是 JSON/API。建议对输入族与查询统一规范化，或在入口明确拒绝有歧义的空白。复验需比较标准输入与带空白输入的面积、周长、各族长度和临界值，保证不产生静默错误。
