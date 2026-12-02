# Tidal Council · 潮口议会

八次潮汐、三块候鸟停歇地、四步闸门行程。你能看到本轮和下一轮的鸟群与潮情。降低水位会露出泥滩，抬高水位有利于开阔水池，中水位给芦苇边缘留出最多位置。每安置一只候鸟得一分。地图会随闸位和潮位改变。

![首轮的保护区地图、闸门和鸟群](evidence/desktop.png)

## 开始一季

在本目录启动静态服务器，然后打开 <http://127.0.0.1:8000/>。浏览器界面为英文。游戏只读取本地静态资源。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

1. 查看 **Incoming flocks**。每种鸟的两个数字是到达数量和对应栖地的容量。**Next watch** 预告下轮的潮情和数量。
2. 点击 **Drain / Balance / Retain** 预演，地图和 **Projected shelter** 同步更新。相邻闸位耗一步，跨两档耗两步。维持现状免费，行程整季共用。
3. 点击地图上的 A、B、C 可以查看各栖地的鸟种、水位偏好和本轮容量。点击 **Receive flock** 才会扣减行程和结算。本轮结果自动存入当前浏览器。关闭网页并回到同一地址可继续。**View season log** 可回看已结算轮次。
4. 季末的 **Passage notes** 会指出哪个栖地未能安置的候鸟最多，并找出当时预算允许、可改善当轮结果的闸位。点击 **Review watch** 能逐鸟种核对；季末还可从该轮重新游玩，保留之前的决定，替换该轮及以后的存档。八轮结束显示总分和安置比例。**Replay this season** 重置同一种子。**New season** 可选择 0–999999 的种子，开始后替换本设备中的本局记录。

默认种子 1847 有 161 只鸟经过。始终保持中闸可安置 124 只，使用下一轮预测的示例策略可安置 137 只。记录中的五组固定种子展示了不同策略的差异。[策略与结果](evidence/v0.txt)

## 复验

游戏本体不依赖构建工具。模型测试使用 Node.js。浏览器验收脚本使用 Python Playwright 和 Chromium，环境变量 CHROMIUM 可指定二进制，EVIDENCE 可指定新证据目录。制图脚本依赖 NumPy、SciPy、Pillow，只有重制随仓地图时才需要运行。

```sh
node tests/model.test.mjs
node tests/probe.mjs
python tests/browser.py
```

- 新版兼容第一版存档。同一浏览器的标签页会同步；同时提交只会结算同一轮一次。上述 localhost 启动方法或 HTTPS 提供跨页锁。
- [模型验收](evidence/model.txt) 覆盖合法状态、资源约束、季末锁定、确定性、逐轮储存恢复和无效存档。
- [Chromium 交互记录](evidence/browser.txt) 包含关闭标签页后续玩、键盘打开指南、八轮结算、逐轮记录、指定种子和触屏提交。[手机实图](evidence/mobile.png) · [季末实图](evidence/terminal.png)
- [复盘实图](evidence/review.png) 展示一轮的实测取舍。第一轮放水比蓄水多安置了 4 只滨鹬和 6 只长脚鹬，少安置 1 只水鸭，合计多 9 只。[迭代与评审处理](docs/iterations.md)
- [四方向与三项作品参照](docs/design.md) 记录选择和比较。应用了 Codex Designer 原生分支 8485e3b 的 SKILL.md、design-methodology 和 wish-toolkit（2026-12-01 读取），实际运行 Python Playwright。项目采用本地原生开发流程。
- [元数据](project.json) 提供版本与证据映射。本模型服务于策略游戏，鸟数与水位均为虚构。存档依赖浏览器允许该站点的本地存储。
