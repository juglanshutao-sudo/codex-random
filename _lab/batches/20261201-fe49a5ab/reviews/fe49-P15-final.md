# P15 独立最终复验

评审 /root/p01，原 V1 盲审和功能评审者。复验提交 fd810e57bd5e850208832d876e20e343bfe50401，项目树 0bdad6e08240f618ec1bc7982d57f9a6bb6d2c2f。核查时产品目录与该提交无差异。产品内 evidence/v3.sha256 的十项文件均通过校验。Chromium 156.0.8078.79，Linux，独立 Python Playwright 脚本通过环回 HTTP 访问游戏。

**结论：F1、B1 均关闭，V3 排练通过本次独立复验。**

- F1：往同源存储写入 V1 的已解 mask 129，再重新打开页面。走 2 步且 best=null 的局面显示最佳 2；走 2 步且 best=8 的局面显示最佳 2；走 4 步且历史 best=2 的局面保留最佳 2。实际页面均未显示 null。
- B1：首页的规则明确列出上、下、左、右。点按初始 3×3 的 A1，逐格比较只改变 A1、B1、A2，与文字一致。
- 360×640 触摸视口，第三章先真实按 C3，正式步数为 1，再请求提示打开演练。独立求解器枚举 32 种首行按法，逐行消去前一行，得到四组可行集合、最短九步，与弹窗的计数完全一致。根据屏幕给出的按键和曼哈顿距离逐格核对，九个正向帧均正确，最终恰好等于目标。Previous 回退的九个帧逐帧复原，首尾相应方向按钮禁用。抽查 A1、C3、E5 的触及次数分别为 1、3、1；移动截图中 C3 解释列出 C2、B3、C3 三格。归档桌面第二章截图的 B2 显示两次翻转与偶数保留。
- 返回游戏后，原棋面、目标、步数与原提示均一致。排练前后浏览器存档原始字符串 SHA-256 均为 ff0b654160741eabcb89b712e8d9442f6285f3dd62c7634fa28297b9daa6d7fb；再次载入后仍保留原棋面和 1 步。手机页面和弹窗均无横向溢出，整个流程没有未捕获的页面错误。
- Node 引擎与恢复测试均通过。2×2 全部 16 种、3×3 全部 512 种变化量、4×4 抽查 1237 种变化量均与按键穷举符合。另核验 300 张生成图。

原始执行输出（独立脚本，无产品代码导入）：
Chromium 156.0.8078.79
Legacy 2 None => Chart complete in 2 moves. Best on this chart: 2.
Legacy 2 8 => Chart complete in 2 moves. Best on this chart: 2.
Legacy 4 2 => Chart complete in 4 moves. Best on this chart: 2.
Rules Press a lantern to flip it and any neighbors directly above, below, left or right. Match the target chart.
A1 physical diff: A1,B1,A2; no diagonal.
Mobile route 4 different press sets solve this position. This shortest set uses 9 moves. independent 4 sets, best 9
Parity 0 1 A1 flips A1 once. An odd count reverses its starting state, so it ends light.
Parity 12 3 C2, B3, C3 flip C3 3 times. An odd count reverses its starting state, so it ends light.
Parity 24 1 E4 flips E5 once. An odd count reverses its starting state, so it ends light.
All 9 forward and reverse frames matched; main game moves 1 save SHA256 before/after ff0b654160741eabcb89b712e8d9442f6285f3dd62c7634fa28297b9daa6d7fb ff0b654160741eabcb89b712e8d9442f6285f3dd62c7634fa28297b9daa6d7fb horizontal overflow 0, errors 0

本次移动操作在 Chromium 触摸模拟器中完成，没有使用实体手机。独立的 5×5 枚举与逐帧复验覆盖上述中盘。原始脚本 /tmp/fe49-P15-final-check.py，截图 /tmp/fe49-P15-mobile-route.png，运行日志 /tmp/fe49-P15-final-check.log。产品文件和 Git 状态未改动。
