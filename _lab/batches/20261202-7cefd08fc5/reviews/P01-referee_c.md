# P01 · Facet envelope · 复现与反例

referee_c，第三独立科研评审。冻结提交 b0bda388。从 /tmp/7ce-freeze/v1/P01 复制至临时目录执行下列命令。V1 的 H1/H2 在申明范围内复现，扫描结果另有一个输入一致性缺陷和一个已声明的科学限制。

## 复现

运行 `node check.mjs` 与 `python reproduce.py --out /tmp/refc7/p01results`。五种能量尺度、重复边与非闭合测试通过。55 个解析点、固定种子 710221 的 100 个 Qhull 对照重跑生成的三个 JSON 与留档逐字节一致。两过渡位置绝对误差分别为 4.099e-11、3.541e-11，最大面积相对误差 1.776e-15，按周长归一的 Qhull 边长偏差小于 1.56e-15。

额外独立解析基准用 3 至 64 边正多边形，法线相位 19°，内切圆半径 h 取 1e-90、1、1e90；加 (0.17h,-0.21h) 的平移投影。186 例未漏边，面积和周长与 mh²tan(π/m)、2mhtan(π/m) 的最大相对误差为 3.775e-15、3.553e-15。复查命令：

```sh
node --input-type=module <<'JS'
import {shape} from './model.mjs';
let count=0,da=0,dp=0;
for(let m=3;m<=64;m++) for(const h of [1e-90,1,1e90]){
  const rows=Array.from({length:m},(_,i)=>{
    const angle=19+360*i/m,t=angle*Math.PI/180;
    return {angle,energy:h*(1+0.17*Math.cos(t)-0.21*Math.sin(t)),family:'A'};
  });
  const s=shape(rows),k=m*Math.tan(Math.PI/m);
  if(s.active.length!==m) throw Error('missing facet');
  da=Math.max(da,Math.abs(s.area/(k*h*h)-1));
  dp=Math.max(dp,Math.abs(s.perimeter/(2*k*h)-1));count++;
} console.log(count,da,dp);
JS
```

## 反例与复验条件

1. 方向表的标签能在形态输出中规范化，却在扫描结果中丢掉全部所选边长。实际调用：

   ```sh
   node --input-type=module <<'JS'
   import {shape,sweep} from './model.mjs';
   const a=[0,90,180,270].map((angle,i)=>({angle,energy:1,family:i%2?'Y':' X '}));
   console.log(shape(a).faces.map(f=>f.family));
   for(const f of ['X',' X '])try{console.log(sweep(a,f,.5,1.5,2).points.map(p=>[p.area,p.selectedLength]))}catch(e){console.log(e.message)}
   JS
   ```

   输出的标签为 X,Y,X,Y。用 X 查询提示 Unknown sweep family，用带空格的名称查询则给出 [[2,0],[4,0],[6,0]]。由于 x=±倍率，y=±1，两条 X 边总长应始终为 4。用统一规范化后的标签查询，重跑两种拼写并检查边长、面积与曲线。

2. `node cli.mjs sweep examples/square.json Diagonal 0.1 4.1 2` 仅得到 0.7071067812 的临界区间。三点活动边数均为 4，中间 8 面区完全没有被网格采到；虽然起终两组不同，包含 √2 的退出事件仍被漏掉。README 已准确说明局限。若升级为完整事件扫描，应输出两处阈值，同时覆盖同一网格单元中含多事件的其他非对称构造。
