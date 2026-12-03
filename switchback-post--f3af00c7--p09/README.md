# 折线邮车 · Switchback Post

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

一款可以在方格纸上复现的单人惯性竞速游戏。让邮车在三条原创线路上依序盖戳、冲过终点。盐湾的弯道先教会你刹车，采石场要求折返，双环交换站让你在交叉路口决定取道顺序。适合喜欢纸笔解谜的玩家和讲解向量的数学活动。

**立即驾驶**　打开 [index.html](index.html)。全部脚本随附，可离线双击。也可在本目录运行以下命令，访问 http://127.0.0.1:43109/ 。

```sh
python3 -m http.server 43109 --bind 127.0.0.1
```

**纸上挑战**　下载 [A4 路书与答案](examples/route-book.pdf)，打印前 3 页发给玩家。后 3 页给出带有逐笔落点、速度的答案。也可打开[打印页面](print.html)。每图 24 笔空格，用完后可接纸。

## 驾驶方法

1. 方框是起点，初速为 (0,0)。触屏点选九宫格先预览落点和速度，再点“确认落笔”；也可换方向或取消。鼠标单击或键盘 QWE / ASD / ZXC 可直接落笔。右、下为正，每个分量可变 −1、0、+1，中间的 S 保持速度。
2. 每笔先改速度，再从当前格点沿新速度画直线。比如已有速度 (2,0)，调 (−1,+1) 后，向右、向下各走一格。原地停留也计一笔。
3. 浅色路面及其边框都可行驶。沿边、恰好擦过内角合法。整笔只要有一点超出路面，即使已冲过终点，仍以越界结束。
4. 逐一按箭头穿过 1、2……、F。逆向或越序过门不盖戳。门位于半格处，其端点有效。同笔多门按路径上的相交次序处理。终点无停车要求。
5. 每条邮路分别保存当前行程和个人最佳。可重开、逐笔复盘本人路线或最短解，再返回继续驾驶。导出当前显示进度的文本坐标，或在“录入纸上路线”里粘贴从起点开始的逐行 x,y。输入错误保留原行程。

6. 在任一回放的有效笔数处，选“从此笔练习”。改变下一笔加速度，比较同笔参照和练习落点。可从分岔点重试或返回原回放。练习可独立导出，刷新或换线即返回该线路的挑战存档，练习成绩独立于个人最佳。

| 线路 | 编号 / CLI 代号 | 最短笔数 | BFS 展开状态数 |
|---|---|---:|---:|
| 盐湾短线 | SB–01 / salt | 7 | 647 |
| 采石场折返 | SB–02 / quarry | 17 | 4,757 |
| 双环交换站 | SB–03 / exchange | 19 | 12,827 |

## 可复现裁判

```sh
node cli.js solve salt
node cli.js solve quarry
node cli.js solve exchange
node cli.js replay salt examples/salt-reverse.json
node cli.js replay salt examples/salt-crash.json
node cli.js replay quarry examples/quarry-optimal.json
node tests/check.js
python3 tests/oracle.py
```

CLI 接受含 course 和 actions（加速度数组）或 points（连续格点）的 JSON。浏览器坐标输入用每行两个逗号分隔的整数。最短解只列举其中一条，平手时按九宫格从左上到右下取首解。

- **覆盖裁定**　对每个道路矩形求线段参数的闭区间，依起点排序并合并，必须覆盖 [0,1]。门的半格坐标放大二倍，整型分子分母交叉相乘判序。三张固定图的运算在 JavaScript 精确整数范围内。
- **最短性**　状态由格点、速度和已盖邮戳数构成。每条合法指令花费一笔，队列按深度展开，首次到达完赛即为最短。有界地图同时限制位置与合法步的速度，搜索有限。
- **不同算法复核**　Python 标准库 Fraction 在每条边界交点切分线段，逐段检查中点和切点，独立求有向门交点；验证三个成功答案、1,500 条固定种子线段以及一张小图的穷举最短路。另有专例固定逆向、越序、门端、跨多门、贴边、越过终点后撞墙。复核范围见 [测试](tests/)。
- **浏览器验证**　Node 24.22.3、Python 3.12、Chromium 156、Playwright Python。游戏和命令行无需 npm 或 pip 依赖。自动回归另需本机 Chromium 与 Python playwright，可选 CHROMIUM 环境变量。运行 `python3 tests/browser.py`。加 `--capture` 可再生成当前界面截图和真实练习坐标。PDF 可用打印页“打印六页路书”另存。

## 设计记录与资料

沿用图纸与邮戳的视觉语言，屏幕、印刷、回放用同一格点约定。主界面公开当前位置、速度、邮门计数。最难的判断是“两个端点都合法，线段中部却越界”；在最小原型中先做内弯与相切反例，之后才扩展地图、解算器与界面。四种布局比较见[设计记录](history/design.md)，版本过程见[阶段记录](history/versions.md)。

- MAA 的数学社团活动给出方格上的加速度和惯性玩法，并强调提前规划。本作把多人轮流竞速改成可复盘的单人顺序投递，增加方向邮门。参考活动页面，未复制其附件图。[MAA Racetrack](https://connect.maa.org/viewdocument/racetrack?CommunityKey=23b1e210-33fb-4cc6-b294-019eb20eba58&tab=librarydocuments)
- Bekos 等人研究 RaceTrack 的最优算法。我们用含邮戳进度的有限状态 BFS，限定三张轴对齐矩形并集地图。论文更广的几何与理论复杂度超出此实现。[Algorithms and Insights for RaceTrack，FUN 2016](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.FUN.2016.6)
- NRICH 的一页材料展示静止起步、前一步速度约束、纸笔坐标以及出界约定。本作采用 MAA 的每轴一格，NRICH 这份规则使用每轴两格。路书采用自绘地图与独立判定。[NRICH Vector Racer 规则 PDF](https://nrich.maths.org/content/id/8039/Vector%20racer%20-%20rules.pdf)
- 界面工作参考 Codex Designer 自主创作分支的布局比较、真实截图和触屏验证流程。[Codex Designer](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md)

游戏未提供自定义赛道编辑、多车碰撞或多人实时对战。每门均在单独的半格截线上，三图不含同点重合门。本机浏览器存储被禁用时仍可操作并导出坐标。直接打开文件时本机存储行为依浏览器而异，固定地址的本地 HTTP 模式适合长期留档。[桌面行车](evidence/desktop-play.png)、[手机预览](evidence/mobile-preview.png)及[双环分岔练习](evidence/branch-practice.png)均为 Chromium 实际运行截图。

所有地图、程序、文字和示例为本项目原创，采用 [MIT 许可](LICENSE)。参照网站和论文各自保留版权，仅链接和归纳规则。采用系统字体，项目未分发第三方字体文件。目录 switchback-post--f3af00c7--p09，负责人为批次 P09 项目代理。
