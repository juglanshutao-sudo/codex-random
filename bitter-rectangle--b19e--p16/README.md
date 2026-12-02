# Bitter Rectangle · 苦角巧克力

每人咬一块，连同它右侧、下方和右下方的所有剩余巧克力一起拿走。把左上角毒块 A1 留给对手即获胜。你执先，与精确求解的 chocolatier 对战。六个挑战从长方形、双行、正方形进入不规则残局。自由对弈可自选 1–8 列和 1–6 行，至少两格。

![桌面实机游戏](evidence/desktop-v3.png)

## 开始

在此目录运行 `python -m http.server 8000`，用现代浏览器打开 `http://localhost:8000/`。静态 HTTP 提供 ES 模块及 Web Worker，字体和插图随游戏提供，无需联网或构建。

- 点击方格直接吃掉右下区域。鼠标预览要消失的格子。键盘用 Tab 进入棋盘，方向键移动，Enter 或空格确认。点 A1 会先确认。
- **Ask for a hint** 显示一个最短必胜步或败势中的最长抵抗步。**Inspect proof** 展开对手可选的安全回应。**Explore branches** 可从胜态的见证开始、在败态尝试任一安全回应、退回改走另一条线，直到只剩毒格。探索不会消耗实战回合。**Download strategy tree** 导出完整策略 DAG，坐标为从零起的行列。
- **Campaign** 自选关卡。胜局标记、当前盘面及本局记录保存在浏览器本站点的 localStorage。每关胜绩单独保存，同一浏览器的多个标签页均能累积成绩。共享的实时对局在刷新后取最后一次保存的记录。选择另一关或新建自由盘会替换本局。**View replay** 逐步回看，**Return to match** 返回实时对局。
- 演示首局可在初始盘请求提示，点击 **D3**，与电脑轮流行动。依提示完成一局需要 11 次安全咬格。也可主动吃毒试验负局的回放和重开。

若后台求解器加载、计算失败或 8 秒没有响应，界面会显示当前回合的恢复按钮。**Retry solver** 重建后台求解器，**Use local solver** 改用同一套有界精确算法在本页求解。已落下的咬格和所处回合均保留。

运行 `node demo/first-batch.mjs` 可在终端独立复现 [逐步样局](demo/first-batch.txt)。

## 搜索与证明

各行按从上到下的剩余长度编码，单击 (r,c) 后，第 r 行往下的行宽截短到 c，空行删除。每次动作严格减少面积。唯一安全终止局面是 [1]，轮到的人输；主动选择毒格立即输。安全策略搜索可以省略这个永远输的动作。缓存将行长串与转置行长串取字典序较小者，只存结果和距离，最后在当前朝向选择动作。

子局中有败态则本局胜，只有胜态子局则本局败。胜方最短取胜，败方最长抵抗。同样距离的安全步按行列顺序决定。局面距离只数剩余安全动作，最后强制吞毒不计。下载证明中每个胜态有一个送入败态的见证，每个败态列全所有安全动作。它证明从当前局面能否强制取胜。上限 8 × 6 产生最多 3002 个非空 Ferrers 形，独立 worker 计算，盘面输入先校验。证书将相同状态共享为节点。

## 两种能复用的策略

在 **Mirror Cut** 开局请求提示，在策略树中走 B2。余下两条臂等长。点 D1 后将得到镜像回应 A4，退一步改点 A2 则得到 B1。两者都把对称局面还给对手。**Twin Strips** 中上行比下行恰好多一格属于败态。在对应盘形浏览证明会出现这一结构的说明。测试穷举了边长 2–6 的五个方盘镜像族和上行宽 2–8 的七个双行败态。[移动端证明分支](evidence/mirror-branches-v3.png)

## 复验

`node tests/engine.mjs` 将 5 × 4 内的全部 125 个非空 Ferrers 形与独立位图求解器比较，验证六关、最大盘的策略证书和异常输入。安装 Python Playwright 后运行 `python tests/browser.py`，使用本机 Chromium 实际完成六关，在 1366、390、320 像素视口检查布局，检验触控、重载、历史、主动吞毒和导出。`python tests/recovery.py` 在两个同源标签页实际互相切换、赢棋、重开，故意提供损坏及不响应的 worker 后检验恢复。可用 CHROMIUM 指定浏览器路径；BITTER_EVIDENCE 可指定 browser.py 的截图目录。

- [独立 V1 评审](reviews/independent.md) · [多标签和求解器故障复验](evidence/v2-recovery.txt)
- [V3 算法与局形族验证](evidence/v3-engine.txt) · [V3 完整浏览器验证](evidence/v3-browser.txt) · [V3 文件校验](evidence/v3-sources.sha256)
- [设计和三个参照](docs/design.md) · [迭代记录](ITERATIONS.md)
- [V0 算法输出](evidence/v0-engine.txt) · [V1 浏览器输出](evidence/v1-browser.txt)
- [手机截图](evidence/mobile-v3.png) · [获胜截图](evidence/won-v3.png)

游戏逻辑在 engine.mjs，浏览器状态在 app.mjs，独立计算在 worker.mjs。手工设计的素材在 assets。Instrument Serif 使用 SIL OFL（见 assets/OFL.txt），其余为本项目原创实现与图形，遵循仓库适用条件。视觉及运行验证采用 Linux Chromium 与触屏模拟，尚未在实体设备、Safari 或读屏软件实测。负责人 /root/p16。

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
