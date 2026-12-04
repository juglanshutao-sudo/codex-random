# V4-N46-E013739F-P09-R1 · 下拍预报与同源存档

使用 Chromium 156.0.8078.79，在一个真实浏览器上下文中以同一 HTTP 地址先打开 A、B。第 009 图由 A 实际飞行，仍停在起点的 B 只点击一次「下拍预报」。随后从同源新开 C 并刷新 A。脚本从两页界面读取拍号、状态与按钮，从浏览器 localStorage 读取正式航迹、练习分支和最佳成绩。截图均取自新开的 C。

| 操作 | 指定基线 | 修复版 |
| --- | --- | --- |
| A 原地盘旋一次，B 关闭预报 | C 与刷新后的 A 都显示 00 拍，动作被清空 | 两页都是 01 拍、600 米，保有动作 6，预报已关闭 |
| A 用 12 拍完赛，在回放第 1 拍改向西试飞，B 关闭预报 | 回到起点，试飞和最佳成绩消失 | 两页均续至试飞第 02 拍，原航迹 12 步、试飞后缀 5、最佳 12 拍都保留 |
| B 先关预报，旧 A 再飞一步 | 刷新后预报重新开启 | 刷新后续飞到 01 拍，预报仍关闭 |
| 载入只含旧版 forecast 字段的存档，续飞、刷新、重新开启预报 | 通过 | 通过 |

正式及练习两组均比较了点击前后的完整飞行存档。修复版中两次序列化字符串均逐字节一致。开关只写独立偏好键。读取时优先采用独立偏好，已有 v1 航迹中的 forecast 字段继续作为回退值。

[基线实录](before.txt) · [修复实录](after.txt) · [基线 C 截图](before.png) · [修复版 C 截图](after.png)

## 复验

基线提交 `4a833156dad32111ff400790cc4431bcf71eb575` 的 ui.js blob 为 `ed4840bc45dc77c03ee0a29a82b0985efd5a97c7`。修复版 ui.js blob 为 `e2b52cf9a6a854be02be137097f62d1d04bacc86`。在安装了 Python、Playwright 与 Chromium 的机器，从修复分支的项目目录运行下列命令。两个版本使用同一脚本，基线预期退出 1，修复版预期退出 0。

```bash
baseline_dir=$(mktemp -d)
git -C .. archive 4a833156dad32111ff400790cc4431bcf71eb575:cloudmark-rally--e013--p09 | tar -xf - -C "$baseline_dir"
python3 -B tests/forecast_tabs.py --root "$baseline_dir"
python3 -B tests/forecast_tabs.py
```

已有桌面与触屏操作、键盘焦点、分岔试飞、旧存档恢复及 96 张航图的独立坐标回放也已通过。相应入口为 `tests/browser.py --checks-only`、`tests/access.py --checks-only`、`tests/fork.py`、`tests/verify.py`。
