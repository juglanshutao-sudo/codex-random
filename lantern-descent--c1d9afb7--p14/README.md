# Lantern Descent · 灯下岩层

独玩、回合制洞穴采样游戏。你带着 15 格灯油站在井口，只看得见第一圈洞口。洞里有七种矿物和两处旧油罐。将三种矿物带回地表即完成勘探，剩余灯油和沿路找到的补给决定还能探多远。

![勘探途中，带着三种矿样估算三格油的回程](evidence/desktop-play.png)

## 开始勘探

直接打开 `index.html` 即可游玩。也可以在此目录执行 `python3 -m http.server 8000`，打开 `http://localhost:8000`。游戏运行时无需安装依赖、联网或注册。推荐使用本地 HTTP 以便稳定恢复同一来源的存档。

1. 选择地图上的相邻洞室，或点击通道按钮。数字键与通道编号对应。首次进入花费界面显示的 1 或 2 格油，走向已勘测洞室只需 1 格。
2. 进入新室自动采样或取得 4 格备用油。按 **S** 探照，用 1 格油查看全部相邻未明洞口的物资。探照不会揭开洞口之后的路线。
3. 按已知路径返回井口，选择“结束勘探”封存全部矿样。也可在井下按 **R** 呼叫绞车，撤出时最后装箱的一种矿物会掉落。用绞车完成任务通常需要先找到四种。
4. 活着交回不足三种计为提前收队。在井下灯油归零且未获补给会遗失整箱标本。思考、查看玩法或切换窗口均不耗油。
5. 同洞编号复现相同地形、物资和费用。可用同洞重试研究路线，或更换编号。每次合法行动后在当前浏览器自动保存；结束状态也能恢复。

## 复核与演示

- 核心验证：`node tests/runs.cjs`。加 `--record` 可重新生成 [固定种子报告](evidence/runs.json)。256 个种子均连通，并找到了徒步达标的完整路径。
- 浏览器复核：安装 Python 的 Playwright 和 Chromium 后执行 `python3 tests/browser.py`。脚本使用临时回环 HTTP 端口，默认从 PATH 寻找 chromium，也支持 CHROMIUM 环境变量。它实际点击、按键、触摸、刷新，并重新生成截图和 [浏览器报告](evidence/browser.json)。
- [徒步归档](evidence/walk-finish.png) · [绞车归档](evidence/winch-finish.png) · [提前收队](evidence/early-finish.png) · [灯灭失败](evidence/loss-finish.png) · [手机实玩](evidence/mobile-play.png)
- [玩法、参照与四种设计方向](docs/design.md) · [阶段和实验记录](docs/stages.md)

引擎、勘探文案、岩层绘制和矿物插画均为本项目原创，代码与素材采用 [MIT 许可](LICENSE)。字体从设备的 Georgia、中文宋体与系统字体中选取。浏览器证据由项目脚本使用 Chromium 生成。
