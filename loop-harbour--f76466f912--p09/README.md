# 回环渡口 · Loop Harbour

> V3 已通过独立终验。[评审与版本](../_lab/batches/20261202-f76466f912/reviews/P09/README.md) · [批次运行记录](../_lab/batches/20261202-f76466f912/clean-run/README.md) · [同批作品与启动命令](../_lab/batches/20261202-f76466f912/README.md)

一场沿两道回环航线交锋的棋局。先在三道残局里学会内环、外环与双弧，再切换人机或同屏双人，从完整开局走到终局。纯前端，无需账户、构建或网络素材。

在本目录运行 `python -m http.server 7109 --bind 127.0.0.1`，用浏览器打开 **http://127.0.0.1:7109**。选择己方棋子，再点目的格；有多条吃子路线时可分别预览，确认后按「落子」。首题已选 B3，点击 D2 即可检查不同路线。

棋谱保存在当前浏览器当前源的本地存储中，每种玩法及每道题独立保存。「棋谱回放」可以逐手回看。电脑使用确定性两层搜索，适合练习；双方同意后也可以提前按子数收局，人机局中电脑默认接受。键盘通过 Tab 到棋盘、方向键移动、空格或 Enter 确认。游戏不采集或上传数据。

## 验证

- `node tests/spike.mjs` 验证单弧、多弧和阻挡。
- `node tests/rules.mjs` 用独立几何模型对照有向轨道，完成一次整局并重读棋谱。
- 安装 Python Playwright 与 Chromium，先启动上述本机服务器，再运行 `python tests/browser.py`。环境可设 `GAME_URL` 及 `CHROMIUM`。脚本实际操作桌面和触屏尺寸并保存截图。

[桌面画面](evidence/desktop.png) · [小屏画面](evidence/mobile.png) · [设计、参照和验证过程](docs/design.md) · [规则结果](evidence/rules.txt)

棋盘、棋子、图标、残局及代码均为本项目原创；玩法参照和变体差异见设计记录。浏览器调用本机字体。项目无需运行时第三方库。

## 带走棋谱和逐段读线
用「导出棋谱」保存 JSON。在另一浏览器打开游戏，按「导入棋谱」，选择文件后核对玩法和手数，再确认载入。文件包含初始棋位、走过的具体航线和协议收局状态。可下载本目录中的 [双弯残局示例](evidence/double-bend.json) 试用。每回合吃子预览或复盘都可按「逐段读线」，对照棋盘上加深的一段，区分直线、绕内环和绕外环。[逐段读线画面](evidence/route-reading.png)

运行 `node tests/transfer.mjs` 验证棋谱边界与分段重组。运行 `python tests/confirm.py` 验证确认框暂停/恢复电脑回合。浏览器测试默认由 Playwright 按原文件提供本机页面，也可指定 `GAME_URL=http://127.0.0.1:7109 python tests/browser.py` 检验已启动的服务器。[浏览器实测](evidence/v3-browser.txt) · [确认时序实测](evidence/v2-confirm.txt)
