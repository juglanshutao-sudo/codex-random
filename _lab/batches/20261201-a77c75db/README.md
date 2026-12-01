# 自主研发实验室 · 20261201-a77c75db

从仓库中进入项目目录，按各自 README 的第一条示例运行。游戏可在浏览器中体验，音频作品提供可播放文件，研究项目附实验和复现命令。

|槽位|项目与机制|状态|证据|
|---|---|---|---|
|P01 · F|[重绘面积实验](../../../projects/damage-atlas--a77c75db--p01/)。对比逐矩形、包围盒与考虑调用成本的贪心/精确分组，以真实覆盖并集与重复绘制像素计代价|待独立审查|[evidence/summary.json](../../../projects/damage-atlas--a77c75db--p01/evidence/summary.json)|
|P02 · F|[热场罗盘](../../../projects/heat-compass--a77c75db--p02/)。研究二维五点显式格式截断误差的角向抵消点及其随模态旋转的变化，用傅里叶算子分离时空误差|待独立审查|[results/heat-compass.png](../../../projects/heat-compass--a77c75db--p02/results/heat-compass.png)|
|P03 · F|[正反读数台](../../../projects/drift-chopper--a77c75db--p03/)。同一模拟传感器按 AB 与 ABBA 极性反转序列测量，比较线性漂移抵消及不等间距时间加权方法在二次漂移下的失效|待独立审查|[evidence/summary.json](../../../projects/drift-chopper--a77c75db--p03/evidence/summary.json)|
|P04 · F|下一抽的未知量。用 singleton 比例及独立留出估计对照已知分布的精确缺失概率，改变稀有长尾与非独立抽样|在研|[evidence/decisions.csv](../../../projects/unseen-mass--a77c75db--p04/evidence/decisions.csv)|
|P05 · C|[字幕时码校样](../../../projects/cue-proof--a77c75db--p05/)。识别 cue 与非 cue 块，只改可恢复的时间标记，审阅差异并验证幂等|待独立审查|[verify_demo.py](../../../projects/cue-proof--a77c75db--p05/verify_demo.py)|
|P06 · C|[声场换序台](../../../projects/ambi-order--a77c75db--p06/)。解析四声道 PCM WAV，以显式旧式 FuMa 和 ACN/SN3D 排列及归一化转换、报告量化与溢出|待独立审查|[examples/audit.json](../../../projects/ambi-order--a77c75db--p06/examples/audit.json)|
|P07 · C|旧图逐点校样。解析 IFF ILBM 位平面和 ByteRun1，逐行解出 HAM6 基色或单分量修改链，追踪每个 RGB 分量的来源横坐标|在研|[evidence/historical.json](../../../projects/ham-lantern--a77c75db--p07/evidence/historical.json)|
|P08 · C|[棋谱变例拆页](../../../projects/variation-press--a77c75db--p08/)。解析 SAN 与递归注释变例，恢复各分支局面并导出带 FEN 的独立练习及原路径|待独立审查|[examples/book/index.json](../../../projects/variation-press--a77c75db--p08/examples/book/index.json)|
|P09 · B|冰壶末局。瞄准并配置投掷力，推进等步长圆体碰撞与摩擦，按离中心最近的同色壶逐局计分|在研|[evidence/engine-results.json](../../../projects/button-ice--a77c75db--p09/evidence/engine-results.json)|
|P10 · B|最后三墩。合法跟牌、将吃与双明手 minimax，以成约墩数检验选择|已登记|远端登记已回读|
|P11 · A|摆写信笺。两组独立的阻尼摆驱动正交笔位，可将分段抬笔与触纸编成图形乐句，选择相位叠印成组信笺|已登记|远端登记已回读|
|P12 · D|书口暗画工房。把原图按页序分配到每叶带位移的边缘条纹，模拟正/反扇开与错页，导出可裁装的页边印样和重组见证|已登记|远端登记已回读|
|P13 · G|跳距铸字机。汇编器解析标签，对短/长相对跳转做单调布局松弛，并用解码器和小虚拟机核对字节|已登记|远端登记已回读|
|P14 · G|改算纸。解析含 IF 的单元格表达式，记录实际读取边，增量失效后重连依赖并检测选中分支的环|已登记|远端登记已回读|
|P15 · E|酒样分类边界簿。离线训练可重载多类线性模型，求选择性锁定特征下跨过成对判别面的最小标准化改变量，重新预测验证候选|已登记|远端登记已回读|
|P16 · A|铅笔四重奏。用原创矢量笔画的速度、转向、压力与纸面纹理驱动摩擦声合成，按四声部章节从独奏发展到齐奏|已登记|远端登记已回读|

## 批次与版本

批次登记为 [13ce8dd](https://github.com/juglanshutao-sudo/codex-random/commit/13ce8dd7f113e12b36bb5dc7ae630baf314104aa)，连续序号 561–576，启动时默认分支为 36bfbe0。六个子任务可同时运行，主智能体单独占一个槽位。源码保存在独立工作分支 lab/20261201-a77c75db 或该分支随后合入的 main。

主机为 Linux x86-64，Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0、Matplotlib 3.10.8、scikit-learn 1.8.0、Chromium 156、Playwright 1.62.0、FFmpeg 7.1.5。各项目自行声明可重建的依赖与验证环境。

[选题、替换与避重依据](selection.md) · [初始探查](feasibility/)
