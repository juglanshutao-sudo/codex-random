# 码头换班 · Dockshift

驾驶叉车，把实心三角、圆形和十字货箱分别推至同符号的泊位。条纹闸门起初可以通行；箱子通过时，跟在后方的叉车会接替箱子占住闸口。叉车一旦离开，闸门立即封闭。八个原创班次从三步直线作业走到需要腾挪三类货物的夜班终局。

![第三班的码头、货单与操作区](evidence/desktop-freight.png)

## 开始值班

保留目录结构，用浏览器打开 [index.html](index.html)。也可以在项目目录运行下列命令并打开输出地址的 8000 端口。游戏使用本地 HTML、CSS、JavaScript 和 Canvas，浏览器无需下载安装包。界面文字为英语，以下提供完整中文操作说明。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

- 用方向键、WASD 或图下方的四个方向按钮移动。一格只推一个箱。虚线框与空心标志表示泊位，水面不可通行。已就位的箱仍可移动。
- Z 或 **Undo** 撤销一步，连同箱位、朝向和闸门一起还原。R 或 **Restart** 重开本班。**Show next move** 从当前局面搜索可行的下一步，也能提示当前局面已无解。
- 完成一班后选 **Next shift**。**Shift log** 可回到已解锁的班次。浏览器会在同一来源保存当前路线和每班最佳通关路线，先比推动数，再比总步数。浏览器禁用存储时仍可当场游玩，建议下载自己想保留的证书。
- **Route replay** 可单步前进/后退、拖动时间轴、播放/暂停或直接跳到下一次封闸。粘贴证书后 **Load certificate** 会从对应关卡初始状态逐步核查。**Download JSON** 下载当前已加载的路线。可回放未通关路线，已通关路线会显示 *Clearance verified*。导入的证书仅供查看。

[观看第三班的 12 秒实际操作录像](examples/two-bills.webm) · [终局路线证书](examples/last-departure.json) · [手机首屏](evidence/mobile.png) · [证书回放](evidence/replay.png)

## 三次可以亲自检查的作业

1. **First light** 连续向右三步，每一步都是推箱。第二步时叉车仍占着条纹地板，计数是 0/1。第三步货箱入泊、闸门闭合。按 Z，计数恢复为 0/1。
2. **Latch lane** 从起点按上、右、右，叉车提前合闸。求提示会报告无解。重启后用左、上、右、右、右、下、右、上完成，四次推动、八步。
3. **Dead freight** 两种货箱与中央临时停车位形成路线顺序问题。最低为 12 推、32 步。同一张地图去掉两扇闸，仅需 6 推、20 步。[有闸及无闸的求解输出](evidence/campaign.json)

|班次|货类|最少推动|在最少推动下的最短步数|
|---|---:|---:|---:|
|First light|1|3|3|
|Latch lane|1|4|8|
|Two bills|2|9|23|
|Turntable|2|6|24|
|Cross tide|2|9|31|
|Dead freight|2|12|32|
|Third watch|3|11|34|
|Last departure|3|16|53|

## 搜索与证书

状态保存叉车的确切格位、按关卡货类登记顺序排列的箱位元组及已关闭闸门的位掩码。一次合法动作同时更新叉车、货箱和闸门。A* 优先比较“已推次数 + 剩余推动下界”，同分比较已走步数。对每一货类从专属泊位逆向计算空码头里的推箱距离，也要求原推手位置存在；关闭的闸口会同时阻断箱与推手。每个已遇见的闸门掩码使用单独的下界表。忽略其他箱和实际推手可达性只能低估真实成本。独立 Python 穷举器用另一套坐标与占用转移规则核对最优性。

解答可以在标准终端验证。Node.js 18+ 用于命令行与核心测试；Python 3.10+ 用于独立参考算法。浏览器验收脚本另需 Python Playwright 和 Chromium，本次验证路径为 /usr/bin/chromium；录制演示另用 FFmpeg。全部游戏逻辑和美术均可离线运行。

```sh
node examples/demo.js
node examples/demo.js --certificate 8
node examples/demo.js --check examples/last-departure.json
node tests/core.test.js
python3 tests/oracle.py
python3 tests/browser_flow.py
python3 tests/capture.py
```

搜索默认展开上限为 180000 个状态，达到上限会单独返回 limit。封闸掩码允许至多 16 扇门，编辑器外部自定义地图不是本版界面功能。导入路线限 20000 步，非 URDL、撞阻、通关后继续输入均会报告错误。此游戏未做真人玩家样本研究，桌面与手机交互验证来自独立评审和真实浏览器中的自动化操作。

## 参照、原创来源与验证

2026-12-01 查阅以下材料。地图与规则扩展由本项目创作；前三关从教学目的手写，其余从原创岸线及自编有种子候选搜索所得，按闸门影响、临时腾挪、货类数量与可读性筛选。叉车、箱子、泊位、浮标及水纹由 Canvas 绘制，起重机标志由项目内矢量路径绘制。没有使用外部素材、关卡包、字体文件或第三方求解器代码。可选验证依赖遵循其各自项目许可。

- JSoko 的死锁图解区分静态死格、冻结和不可达区域。这里为每类箱独立计算逆推动可达格，并允许已到泊位的角落箱。实际查看了说明与分类。[JSoko Deadlocks](https://jsokoapplet.sourceforge.io/sokoban/deadlocks.html)
- YASS 的求解器和优化器项目将找到解与改进路线作为具体用途。这里保留玩家证书与最优推动/步数两个比较指标，采用自有规则与实现。实际查看了作者仓库与 README。[YASS](https://github.com/joriswit/YASS)
- Junghanns 和 Schaeffer 的论文以推箱搜索研究领域知识如何改变搜索规模。本项目记录同一套原创地图在加入闸门知情下界前后的展开数，报告未获改善的图。实际查看了论文目录及摘要。[IJCAI 1999](https://ijcai.org/proceedings/1999/82)
- 设计采用 codex-designer 的 feat/codex-wish-native 工作流，读取 SKILL.md、design-methodology.md、wish-toolkit.md、craft-patterns.md 和建筑网格示例；实际使用本环境的 Python Playwright、Chromium 和 FFmpeg。[设计方向与取舍](docs/design.md)

[迭代及验收记录](docs/iterations.md) · [独立盲审](docs/review-visual.md) · [独立实玩](docs/review-play.md) · [独立算法对照输出](evidence/oracle.txt) · [浏览器全流程原始结果](evidence/browser-flow.txt) · [核心回归输出](evidence/core-tests.txt)
