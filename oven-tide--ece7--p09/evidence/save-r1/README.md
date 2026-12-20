# FDEEP-ECE7-P09-R1 · 标签页存档复验

受验应用属于原批次 `20261201-ece7f16465` 的 P09。原始 `main` 为 `2cb25abb990d5c673b575d37a2c48078cc350a00`，项目树为 `30ce86a6673a36fcb3d0b182b4af6b4d67492bcf`。终版运行代码提交为 `8939af48f62882be54a47594cb2295c87f29c096`，该提交的项目树为 `7af3d593887cd971e7f7be64a45c40dc58ec8ac9`。以下浏览器结果使用真实 Chromium 156.0.8078.79，在回环 HTTP 服务上操作。同源标签共用浏览器上下文。

| 复现 | 观察 |
| --- | --- |
| 基线，两页先开、A 送盐卷、B 只切集市 | B 将三班动作写空。第三页重读晨班为 06:00。[Fairy 用例原始结果](fairy-red.json) · [新页截图](fresh-morning-red.png) |
| 第一版修复 `6e773fe` | 修正了切班写档，但把 Web Locks 与 localStorage 组合后，两页近同时各点一次等待，新页仍可能只读到一班。这个版本已退回。[反例](lock-only-failure.json) |
| 事务版，原 Fairy 用例 | B 切班后，A 的动作仍为 `["load:0"]`。B 再送黑麦脊后，两班均为 `["load:0"]`，第三页晨班为 06:05。[结果](fairy-green.json) · [新页截图](fresh-morning-green.png) |
| 两班交错四次写入 | 第三页分别读得晨班 06:10、集市班 07:30；实际导出动作分别为 `["load:0","heat:200"]`、`["load:0","wait"]`。11 项跨页回归覆盖同班陈旧操作、等长不同历史、撤销、重置、回放、导入确认、旧 v1 和窄屏。[逐项记录](cross-tab-green.json) |
| 两页近同时操作 | 15 个新上下文，每个执行 3 轮双页操作。45 次由新页读取兼容副本，均包含两班已提交的路径。[压力记录](concurrent-green.json) |
| 单页回归与故障 | 三班从开局走到 4/4、5/5、6/6 并导出再导入。320 像素触控模拟可回放。另注入写入中止、旧副本写满、缺少 Web Locks 和 IndexedDB 拒绝，核对了重试、重载与临时游玩的实际行为。[原单页套件](single-tab.txt) · [故障输出](storage-faults.txt) |

另用上次 W9 的导入文件 `oven-tide-shift-2-turn-14.json` 重跑回退。24 个确认前检查点的 v1 原文逐字节相同；确认第 7 轮后，集市班为 07:55、3/5，兼容副本恰好写一次。另两班动作和烘焙温序均通过。[本次文件回放记录](w9-file-replay.json)

Fairy 提供的 GitHub Actions 运行是原始红测。这里的红绿对照均为重新在本地执行该运行中相同的 `oven` 检查，未触发该工作流。[原运行](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47375944064) · [受固定版本约束的 Fairy 测试脚本](https://github.com/juglanshutao-sudo/codex-random/blob/16cac699c7f0f8fbe130501ededaa8c9f089434e/_lab/fairy-browser-wave3-20261204/independent_wave3.py)

## 重跑

从包含本次提交历史的检出进入项目目录，使用 Python Playwright、Chromium 和 Node.js。下面用同一份测试驱动基线及终版，红测预期退出 1。结果与临时站点写到新目录。

```sh
work=$(mktemp -d)
mkdir "$work/baseline"
git archive 2cb25abb990d5c673b575d37a2c48078cc350a00:oven-tide--ece7--p09 | tar -x -C "$work/baseline"
python3 -B tests/save_tabs.py --root "$work/baseline" --case navigation-desktop --output "$work/red.json"
python3 -B tests/save_tabs.py --root . --output "$work/green.json"
node tests/rules.cjs
node tests/replay.cjs examples/morning.json
```

原有的 `python3 -B tests/browser.py` 会重写截图和导出示例。此次运行在受审项目的临时副本上。测试边界为同一来源、同一浏览器配置内的合作页面；没有覆盖浏览器断电、不同设备或 iOS 真机。旧 v1 接入、兼容副本和失败后的恢复行为见[存档说明](../../README.md)。

独立评审另用不同渲染进程的页面执行了 48 轮近同时操作，覆盖同班与跨班、有 Web Locks 与无 Web Locks 四种组合。该驱动也复现了中间版本的丢档。[独立报告](independent-review.md) · [结构化观察](independent-observations.json)
