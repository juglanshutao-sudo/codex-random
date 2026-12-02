# 翻盘夜班 · Flip Service

在夜班餐馆的传菜口翻转一摞双面盘子。每次只能拾起顶部若干盘整摞倒扣，每一盘换面、整段顺序颠倒。七张餐单从四盘的开档练习进展到六盘、零容错的打烊挑战。收工后还可以继续接按精确难度生成的加单。

![开档餐单与可操作盘组](evidence/desktop.png)

## 开档一分钟

在本目录执行 `python3 -m http.server 8000`，用现代浏览器打开 <http://localhost:8000>。无需构建、下载字体或联网。应用使用浏览器原生 ES 模块，需要通过 HTTP 访问。支持触屏、鼠标及键盘。

1. 首单从上到下为 **2↓、3↑、1↓、4↑**。点“翻 2 层”试一次，看到顶部变成 **3↓、2↑**，再点“撤销”取回这一步。
2. 按键 **1、2、3**，即可在五翻限额内完成首单的三步最短解。下载凭据可以得到初态、实际操作、终态和一个最短解。
3. 点“接下一单”继续。点“下一步提示”得到当前盘组的最短后续建议，点“查看最短回放”可以从初始盘组逐步演示。回放不消耗翻盘次数。未出餐时耗尽限额即失败，撤销或重做可恢复。

[小屏截图（Chromium 触屏模拟）](evidence/mobile.png) · [首单出餐凭据](evidence/served-ticket.json) · [设计、参照、阶段证据](DEVELOPMENT.md)

做过一翻后，可点小票上的“复盘我的操作”，逐步比较自己的选择和所有同优第一步。第四单的翻 4、翻 5 都能接最短线；立刻重复相同的翻盘会回到原位，复盘会标出这次绕路消耗的次数。[第四单双分支复盘](evidence/strategy-review.png) · [独立可验的绕路凭据](evidence/detour-ticket.json)

## 规则与运行边界

正数表示正面朝上，负数表示背面朝上；列表第一项是最顶盘。目标固定为 `[1, 2, ..., n]`。数字键 1–6 按深度翻，U 撤销，Esc 退出回放/说明。每一单用订单号确定初态与限额，同一版本的订单可复现。操作自动保存在当前浏览器来源的 localStorage，无法写入时可继续当前页面的游戏。没有帐号或跨设备云存档。

`engine.mjs` 把每盘编码进四个位，在目标节点执行分层广度优先搜索。一次翻盘可原路翻回，因此倒查距离与正向最短路相等。每一步选取距离小一层的邻居，得到一条可重放的最短解。六盘的完整图有 46,080 个状态；首次需要某个盘数时同步建表，随后复用。订单编号最高 999999，难度池有限，不保证所有加单的盘组互异。

## 核验和复现

普通玩家仅需现代浏览器。开发验证使用 Python 3.12、Node 24.22.3、Playwright Python 1.62.0 与 Chromium 156。独立验单器只依赖 Python 标准库，检查给定初态、预算、已走路径和最短路的数学一致性。凭据可编辑，无服务器签名。

```bash
python3 verify.py evidence/served-ticket.json
python3 verify.py evidence/detour-ticket.json
python3 tests/probe.py
PYTHONDONTWRITEBYTECODE=1 python3 tests/oracle.py
PYTHONDONTWRITEBYTECODE=1 python3 tests/strategy.py
# 以下测试额外需要 playwright==1.62.0 和 Chromium 可执行文件
CHROMIUM=/usr/bin/chromium python3 tests/browser.py
```

浏览器脚本自行启动临时回环 HTTP 服务，再跑通整班、下载产物、存档重开、失败恢复与触屏。脚本会更新 evidence 下的浏览器截图和首单凭据。数学测试通过独立的 Python 元组 BFS，对三到六盘全部 **50,352** 种状态逐一核验 JavaScript 路径长度和终点。

负责人 `/root/p11`，目录 `flip-service--6e2fc8--p11`，登记 `20261201-atlas-6e2fc8-P11`。页面、盘子图形、排版、订单和实现均为本项目原创；字体使用系统字体，未打包第三方资产。
