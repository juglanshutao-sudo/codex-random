# P16 问题与文献独立评审 · V1

评审人 `/root/review_theory`，2026-12-03。冻结提交 `1cf82a43e4ae43cc4bc8b6ddd03d7dfecf546634`，项目树 `541acd10a92f7d3b2f64b23424fb602533f54c61`。Linux x86_64，Python 3.12.14。按 git ls-tree/逐 blob 校验导出独立临时目录 /tmp/theory-late-9b6d7c，以下命令在相应项目副本运行。

## 问题、约定和来源

页面初次展示红色首段跨右边进入第二格，两幅截图都标出三格和一个分量。小屏用箭头逐段、下方显示证书，图中每格使用本地坐标。阅读实现前记录了这项视觉观察，随后用真实浏览器核对状态变化。

给本原方向 (a,b) 配速度倍数 d，回到基环面原坐标需 adt、bdt 均为整数，Bézout 给出 dt 为整数。若首回合未遇顶点，同一穿边词便可在各方格重复施加，其在起始格上的循环长度 k 决定参数首返时间 k/d。surface-dynamics 的三方格例子确用右、上两个置换；Zorich 讲义将交换子循环与锥点阶数联系，并提醒检查连通性。sage-flatsurf 轨迹接口区分闭轨道与鞍连接。项目从内点出发，遇任一标记角即停，普通 2π 顶点仍可几何延拓。只有前者中的实验停止规则进入这份证书，README 已注明。在 390 条闭返事件中仅 117 条可用基环面周期直接预测，是指定网格的频数。[surface-dynamics 示例](https://flatsurf.github.io/surface-dynamics/examples/square_tiled_surfaces.html) · [轨迹 API](https://flatsurf.github.io/sage-flatsurf/geometry/straight_line_trajectory.html) · [Zorich，页 97–98](https://math.uchicago.edu/~masur/zorich_leshouches.pdf#page=98)

## 实操和改进

`python -B tests/test_solver.py` 通过 5 项；`python -B tests/experiment.py > rerun.csv` 输出与冻结实验 CSV 逐字节相同。启动 `python -B voyage.py --serve 17416`，另在该回环地址运行 `python -B tests/browser.py http://127.0.0.1:17416 /tmp/theory-late-9b6d7c/shots`。Chromium 156.0.8078.79 实测逐段、键盘、预设、拓扑展开、错误置换、导出与重开在桌面和窄屏均通过。

初始展示改变方格或方向。为隔离局部起点的影响，独立固定三张方格 h=[1,3,2]、v=[2,3,1]、起始格 2、速度 (1,1)，将三份七字段 JSON 交给 `python -B voyage.py -`。局部点 (1/2,1/3) 得边词 R,U，回合映射将 2 经 3 送到 1，再一回合返回 2，首返时间 2；点 (1/3,1/2) 得 U,R，2 经 3 回 2，首返时间 1。恰在两者之间的 (1/2,1/2) 于 t=1/2 到达方格 2 的 NE 角，属于同一个 6π 顶点，全部输入的亏格均为 2。建议补一个只改局部起点的成组操作，展示同一速度下交换边词次序可改变固定起始格的周期。现有首返命题和触顶停止约定通过。
