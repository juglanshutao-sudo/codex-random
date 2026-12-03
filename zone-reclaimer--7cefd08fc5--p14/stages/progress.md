# 版本记录

## V0 · 迁移预留原型

目标是在最小两区队列上验证先算目标空间、后统一修改的可行性。运行 `python stages/v0/probe.py`。源区 A/B/C 中 C 已覆盖到目标，A 与 B 留有效。目标剩余一槽时返回 false，完整源、目标、逻辑表与请求前一致；恰有两槽时复制 A、B，旧源清空且三键均指向目标。实测见 [v0.jsonl](../evidence/v0.jsonl)。此原型未覆盖开放名额、多受害区和读值。

## V1 · 完整离线队列

实现 engine.py 的物理状态机、外部预留与四种状态、多种命令、占用开放名额的拒绝及清理策略。zone.py 提供 CLI 对照和自包含回放，viewer.html 从实际快照呈现每一槽的状态。命令与原始数据都在 README。 `python -B verify.py` 实测 20 个种子各 150 个命令，1888 个成功、1112 个拒绝，24000 次字典基准读对照通过，失败操作前后完整状态序列化相等。恰好迁移两块、无效区零复制、空分母和有效 null 均有定位断言。预设策略分歧轨迹实测 3 比 1，对应 WA 1.250 与 1.083。[验证输出](../evidence/verify.txt)

回放实操使用 Chromium 与 Playwright，桌面 1280×900、手机 390×844；点击 Next clean、聚焦 Previous 并用回车后退、点击 Next step 返回第 13 步。两张完整页面截图均已查看。手机在同一行容纳四槽，标题和计数换行，逻辑表需向下滚动；未测真实触屏。无动画。全部回放通过 CLI 重建。

仍待独立审查。V3 的候选深化是遍历备用区数量并输出首次阻塞位置和原因，让工程师得到具体队列的容量决策；还需检查成功/失败随备用区数是否单调，才能决定能否提前停止扫描。

## V2 · 修复独审三个反例

用冻结的 V1 行为逐项复现：同路径导出会替换输入；大整数经浏览器数字解析后少一；1e400 产生 Infinity 导致内嵌 JSON 打不开。[修复前实测](../evidence/v2/before.txt)

1. 导出前核对规范路径与设备/inode 身份，同路径、符号链接、硬链接及相冲的两个输出均拒绝。先把每个输出写完至临时文件，再逐个替换。每个目标单独原子发布；跨多个文件没有断电事务保证。
2. 物理图只读取展示所需的槽键与状态，命令和读回结果由 Python 以准确文本提供，因此浏览器无需把用户提供的整数转换为 JS Number。真实 Chromium 在写命令与读结果中均显示 9007199254740993。嵌套对象、尖括号、中文共同验证。
3. 读入小数和指数时检查双精度结果是否有限。1e400、-1e400、NaN、Infinity、-Infinity 均在写文件前拒绝。最终回放再用严格 JSON 序列化封住非有限输出。
4. 评审指出指标含义和策略入口不够显眼，回放计数下方现显示 WA 公式和 CLI 对照入口。桌面和手机两种视窗的精确读值截图均已查看。

复现修复后命令为 `python -B verify_exports.py`，结果见 [导出反例验证](../evidence/v2/exports.txt)；V2 入口可运行 `python -B stages/v2/zone.py replay examples/exact-number.json`。V2 源码摘要见 [SHA-256](../evidence/v2/source.sha256)。

## V3 · 跨几何容量扫描

V1 仅重放一种几何；V2 修复导出与回放。V3 直接检查额外容量能否消除本队列全部拒绝。逐个模拟 0 到 N 个额外区，记录队列中首次失败的原命令、可用资源、缺口及累计计数，最后返回最小通过数。所有候选均执行，未用单调性提前终止。扫描逐命令保留首次故障、计数和当前设备，不构建全历史槽位快照。

从新目录生成两份原始报告：

```sh
out=$(mktemp -d)
python -B zone.py scan examples/spare-scan.json --max-extra 3 --json "$out/capacity.json"
python -B zone.py scan examples/open-limit.json --max-extra 4 --json "$out/open-limit.json"
python -B verify_scan.py
```

容量案例从 +0 的第 8 步缺两槽变为 +1 的 9/9 通过；开放名额案例 +0 到 +4 始终第 2 步拒绝。另 15 个种子 × 两策略 × 四种几何的摘要与每步全快照对照，120 组的首错、累计写数、结果均相符。空队列 +0 通过。原始记录见 [容量](../evidence/v3/capacity.txt)、[开放名额](../evidence/v3/open-limit.txt)、[随机比较](../evidence/v3/verify-scan.txt)。真实桌面/窄屏键盘回退与 Next clean 复验见 [浏览器输出](../evidence/v3/browser.txt)。V3 仅对指定队列作有限扫描；不预测业务负载、设备实测时间或未测参数。
