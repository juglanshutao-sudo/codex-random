# V0 设计记录

承诺做一局完整的夜间收工，一次只搬一架两格琴。最大疑问是，玩家会不会忽略两端的区别，以及如何判断为什么转不动。验收要求在首关就能看到键端和落位键纹的呼应，阻挡后能看到扫角，在独立枚举器中能重放五关，并从界面真正抵达结尾。

先用与产品独立的 Python 原型枚举每个全空 2×2 的四条边，同时保留每条边的两种方向。第二种原型则在产品里计算待移动端和对角位置。两种建图方式可逐边比对。初始反例见 v0-corner.txt；从两端颠倒的位置至少还需要三步。v0-search.json 保存五关原始路径、距离与可达数。关卡 4 和 5 从固定种子的场地草案中按通路长度和必要转向筛选，前三关手排。此阶段只验证规则与可解性，理解度需要独立试玩。

## 四种构图

| 方向 | 构图与材料 | 如何看转动 | 取舍 |
|---|---|---|---|
| 节目单与台板 | 米黄纵向节目单、黑莓色舞台墙、木地板居中；凹版道具插画 | 俯视坐标唤起排练场的地贴，键纹对应粉笔印 | 采用。剧情页与棋盘可以并排，窄屏收起长文仍可搬琴。 |
| 调度蓝图 | 满幅靛蓝线框，右下叠硫酸纸标尺，用窄体等宽字 | 展示方形净空和转动半径，最便于测量 | 两端都成为相似的技术符号，散场的叙事较难进入。 |
| 剪影剧场 | 横向深绯幕框、黑色纸偶和象牙灯斑，字幕在台口下缘 | 只在钢琴周围照亮候选格 | 道具剪影辨识度好，但局部照明隐藏远处路径。 |
| 两人手记 | 两页横开本，左页铅笔草图、右页移步轨迹，页边是把手记号 | 用两色铅笔分别圈住支点与移动端 | 手绘足迹会覆盖窄道，对小屏触控不利。 |

遵循已读取的 [Codex Designer 指南](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md) 与[视觉工艺指南](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md)，采用正交视角、可见焦点、实机宽窄截图。

## 实际查阅的参照

- 阅读 LeetCode 1210 的规则与 BFS 实现。横蛇顺转须下方两个格都空。我们将这条净空规则扩展到四个方向和任一支点；单一「水平/垂直」位不足以编码琴键朝向。[题面及源码](https://github.com/doocs/leetcode/blob/main/solution/1200-1299/1210.Minimum%20Moves%20to%20Reach%20Target%20with%20Rotations/README_EN.md)
- 阅读 Simon Tatham 的 Cube。它用方向键在方格上滚动九十度，鼠标可以独立完成操作，计数用于改善路径。我们保留双输入与步数，将方向键限定为平移，使原地转动需要明确的支点选择。[Cube 规则与操作](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/cube.html)
- 阅读 PuzzleScript 的 Action Button。文档将动作输入与方向区分开，并明确指出长按切换开关时应考虑 norepeat_action。本作过滤长按事件，支点选择与旋转分离，用户可在落子前先看清支点。[动作键文档](https://www.puzzlescript.net/Documentation/actionbutton.html)
