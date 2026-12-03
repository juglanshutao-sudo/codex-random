# 风旗弯道 · Pennant Rally

开一辆只能按格点改变速度的赛车，通过顺序旗门再冲线。每拍选择一个二维加速度后提交；速度会延续到下一拍。走过风旗可能锁住下一拍的一个转向轴。第一条山路教你穿门，第二条有两面承诺不同转向的旗，最后一条要求在发夹弯前提前制动。

从本目录运行 `python -m http.server 3000`，在浏览器打开 http://localhost:3000/ 。方向按钮或九宫格选择加速度，按界面上的提交按钮落子。首屏地图显示速度、穿越方向和预计落点。完成任一路线后重开可比较个人成绩；驾驶记录支持分步回放、JSON 导出和导入，本地浏览器保留进行中的比赛。

![第一条赛道的实际驾驶画面](evidence/desktop.png)

## 路线与复算

| 山道编号 | 最少拍数 | 可导入的见证 |
|---|---:|---|
| larch | 6 | [第一条山道](demo/larch.json) |
| split | 6 | [分叉山道](demo/split.json) |
| hook | 14 | [发夹弯](demo/hook.json) |

`node verify.js` 按层搜索并核对顺序穿门、高速碰壁、擦角、锁轴、回放数据和三个终盘。第二条山道的两种风旗路线分别最少 7 拍与 6 拍。[搜索记录](evidence/oracle.txt) · [独立 Python 搜索](oracle.py)

`python browser_check.py --out /tmp/pennant-ui` 在 Chromium 中执行桌面和触控流程。浏览器测试需 Python Playwright 和本机 Chromium；游玩只需现代浏览器。详见[设计、三个参照与 V0](DESIGN.md)、[V1 操作证据](evidence/browser.json)和[移动端画面](evidence/mobile.png)。路线、界面及绘图为本项目创作。最少拍数按本项目的离散运动与碰撞规则计算。
