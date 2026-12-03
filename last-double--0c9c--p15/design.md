# Last Double 取舍与参照

体验目标是让玩家自己走到「拿眼前的格会打平，让两格反而能赢」的分叉，能从同一手重演另一条线。作者选用离线 HTML/CSS/JS 和本机持久化，无运行时网络依赖。

|方向|布局、材质、动作|决定|
|---|---|---|
|磁性赛场|宽幅深绿背景与浅象牙色棋板，双栏成绩条，棋格中用圆与菱形印记记录归属。落子像把磁条扣到两点之间。|入选。所有可落边直接可见，棋谱、记分与场地各有位置。|
|铅笔校样|白色横线稿纸，窄栏手写旁注，框出失误的边，像老师批注。|双人对战时批注的主观语气会泄露策略。|
|机械式记分台|黑底竖向拨轮作主视觉，回合刻度高密排列。|从远处极易辨出领先方，但小屏被记分装置挤占。|
|折页策略书|左右两页同时摆贪吃、让渡两盘，章节式推进。|适合结局比较，但新对局需要完整的单板操作面积。|

实读 codex-designer 的 SKILL、design-methodology、craft-patterns 与 tactile-paper 示例，版本 8485e3b。利用纸面与主场的材质对比。几何印记同时作为玩家标识与得分标签。横/竖边以邻接点标坐标；键盘和点击均直接落边。只在玩家主动求解时标出答案。[设计来源](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3b)

## 三项实际参照

- 读 UCLA Ferguson 点格棋规则及 Strategy Hints。其长链解释了保留控制为何能赚回让出的两格。本作将该想法做成真实 4×2 盘，将取和让的终局用同一个求解器枚举。[规则与策略](https://www.math.ucla.edu/~tom/Games/dots%26boxes_hints.html)
- 查阅 OpenSpiel 的 C++ DoApplyAction、UndoAction、IsTerminal。相邻格独立结算、吃格者续手，是重点核对的游戏语义。本作保存合法着法并以重演恢复局面与归属，所有格填满再结算精确分数；无研究训练框架。[源码](https://github.com/google-deepmind/open_spiel/blob/master/open_spiel/games/dots_and_boxes/dots_and_boxes.cc)
- 查阅 Simon Tatham 的 Loopy 控制与偏好说明。其棋盘可就地辨别尚未确定的连线；本作借鉴可落位置的视觉暗示，操作即落子，结合续手反馈与悔棋。Loopy 的目标是单人推断闭环，本作目标是双人争夺区域。[文档](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/loopy.html)
