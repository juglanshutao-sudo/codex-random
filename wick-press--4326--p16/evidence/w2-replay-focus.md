# W2-WICK · 回放键盘焦点对照

工单 `43268cd3-r1-P16-rework` 修订 2 的键盘项。负责人在同一台 Linux 环境用 Chromium 156.0.8078.79 和 Python Playwright 检查了原审核提交 `3b46330b732d766379d40cbec53ac284ba73542c` 和此候选。原 r2 在手候选的翻页按钮在切幕时保持原节点，关闭时焦点返回入口；本次只提取这两处行为，沿用既有的本局回看和文件导入入口。

在本局 #42 提交 1122，留下草稿 56，下载本局导出文件，再通过“验证回放”选择 #1729 四幕样例。只在开场聚焦一次“下一幕”，随后连续按 Enter；脚本每次读取幕号与 `document.activeElement`。

|累计 Enter 次数|审核版 · 幕 / 焦点|候选 · 幕 / 焦点|
|---:|---|---|
|0|开场 / `next`|开场 / `next`|
|1|第 1 幕 / `BODY`|第 1 幕 / `next`|
|2|第 1 幕 / `BODY`|第 2 幕 / `next`|
|3|第 1 幕 / `BODY`|第 3 幕 / `next`|
|4|第 1 幕 / `BODY`|第 4 幕 / `prev`|
|5|第 1 幕 / `BODY`|第 3 幕 / `prev`|
|6|第 1 幕 / `BODY`|第 2 幕 / `prev`|
|7|第 1 幕 / `BODY`|第 1 幕 / `prev`|
|8|第 1 幕 / `BODY`|开场 / `next`|

- 到达末幕后焦点转到“上一幕”，退回开场后转到“下一幕”。导入零幕回放时两枚翻页按钮均禁用，候选焦点位于“关闭”。
- 分别从导入、本局回看、空回放按 Esc，候选焦点依次回到 `import`、`replay`、`import`。
- 两版在操作前后均保留完全相同的本地存档字符串。刷新后仍显示 #42、一幕、草稿 56；前后下载的本局 JSON 逐字节相同，且解析结果等于存档中的本局。四次下载的 SHA-256 均为 `9976c4d8b6816714f3d2d158c054c1ea0b6775a1e70248221b8a35f87c9067c2`。

## 复现命令

从候选分支的仓库根目录运行。脚本从临时回环端口提供静态文件，使用系统 Chromium；也可通过 `CHROMIUM` 指定浏览器。运行环境需安装 Python Playwright，并可读取上述审核提交。

```sh
project=wick-press--4326--p16
old_site=$(mktemp -d)
git archive 3b46330b732d766379d40cbec53ac284ba73542c "$project" | tar -x -C "$old_site"
python3 -B "$project/tests/replay_focus.py" --site "$old_site/$project" --expect-baseline
python3 -B "$project/tests/replay_focus.py"
```

另在候选的临时副本中执行以下原有回归。规则测试通过；浏览器测试通过四幕胜局、八幕败局、存档重开、下载与回读、篡改拒绝、分支预演、原生按钮键盘操作及移动视口触控。

```sh
suite=$(mktemp -d)
cp -a "$project/." "$suite/"
(cd "$suite" && node tests/game.cjs && python3 -B tests/browser.py)
```
