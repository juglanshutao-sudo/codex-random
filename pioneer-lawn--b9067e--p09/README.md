# 下一门的引球 · Pioneer Lawn

一个回合，四颗球。你控制蓝球，在离散的草场上借球、分送两球、连续过门。温室草坪给你留好了接应，河岸折返要求亲手送出引球，长堤巡回则要连续安排四道门。

## 开球

在本项目目录运行以下命令，再打开浏览器的 `http://127.0.0.1:8000`。游戏需要现代浏览器和能提供静态文件的服务器。Python 3 的标准库即可运行，不需要安装前端依赖，也不请求外部字体、图片、账号或 API。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

先点虚线圈内的活球，或用「本杆行动」选球。贴球时先选蓝球落点，再选被借球落点，按「击出贴球杆」。两个下拉框也支持键盘。蓝球抵达当前门入口且出口空闲时，按「过第 … 门」。每场球谱自动留在当前浏览器的本地存储中，可以切场、刷新、逐步撤销或在「回看球谱」中核对任意一杆。重开会清除此场记录，其他球场保留。

草场下的四球位置表可用 Tab 聚焦，随开球、贴球、通过门或交棒更新。过了非末门后，若前一杆是贴球杆，可在逐杆球谱中打开「复盘接应球」，选另一个被借球落点，查看门后三球距离和当时可借的球。原球谱始终保留，计算截至过门后的下一次选择。

[两条实战路线、接应球复盘与截图](demo/README.md)

## 杆法和计分

- 草场为 A–I、1–7 的九列七行，1 在上方。两点间步数为横纵格数之和。球只能借两步以内的活球。碰中时将蓝球置于其旁，下一杆必须贴球。
- 贴球杆使蓝球沿横或纵走一格，被借球沿横或纵走一格或三格。两球终点必须不同且空闲，可经过其他点。此杆完成后，被借球对本门变死，获得一次续击。
- 在指定入口顺箭头过门，得一门分，另三颗球全部变活。新的续击替换本杆资格。即使上一杆是贴球杆也只得一次。门后仍有活球可借时，玩家也能试逆穿，立即断连且不得分。
- 不能走普通移位杆。没有正门可过且够不到任何活球，即使仍处于一次续击的结算时刻也自动交棒。最后一门直接通关。界面记录首次断连的位置与原因。
- 这是确定性残局。没有随机失手、沿途碰撞、出界球复位、中心柱、球门双穿、轮流对手或整场赛制。三个草场及球谱是构造的训练局，并非赛事记录。[规则来源与逐项差距](docs/references.md)

## 复验与机器输出

前三条命令只用 Node.js 18+ 和 Python 3.9+ 标准库。Python 解谱器用坐标对自行生成候选球路，按束搜索找一条解，未引用浏览器状态机；它不证明最优杆数。核对脚本用 JavaScript 状态机重放并验证每个前缀、关键反例以及续击范围。

```sh
node tests/v0.mjs
python3 tests/solve.py > /tmp/pioneer-solutions.json
cmp /tmp/pioneer-solutions.json demo/solutions.json
node tests/check.mjs
node tests/training.mjs
node replay.mjs 2
node replay.mjs 2 demo/lost.json
```

机器回放可读自定义动作数组。碰球用 `{"kind":"hit","ball":1}`，1、2、3 分别为红、黄、黑；贴球用 `{"kind":"split","blue":39,"other":41}`，格号从左上 A1=0 横向编号至 I7=62。另有 `{"kind":"gate"}` 和 `{"kind":"end"}`。输出每行一个 JSON 对象，包含四球坐标、三球资格、门分、杆数、续击、局面阶段和断连原因。坏输入退出码为 1。

浏览器复验另需 Python Playwright、Chromium 和本地回环端口。脚本自行选择临时端口，可在 `CHROMIUM` 中指定浏览器可执行路径。使用 Playwright 自带的 Chromium 时可省略该变量且让系统 PATH 中无同名浏览器。

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/browser.py --out /tmp/pioneer-frames
python3 tests/revision_browser.py --out /tmp/pioneer-comparison
```

[V3 实战与无障碍树](evidence/v3-browser.json) · [V1 浏览器实测记录](evidence/browser.json) · [规则反例原始输出](evidence/rules.jsonl) · [阶段日志](docs/stages.md) · [评审记录入口](reviews/README.md)

程序、界面、草纹、门夹、球和截图均由本项目创作，图形来自本地 Canvas 绘制。源代码与原创美术采用 [MIT 许可](LICENSE)。字体由浏览器和操作系统提供。
