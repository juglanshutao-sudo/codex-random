# 耳语席 · Whisper Table

一款可以把晚宴倒回任意一拍的单人座次推理游戏。两位宾客各有一桩秘密，五人可以换座，主持人 Alma 固定不动。你先排席，再逐拍检查谁告诉了谁，三拍结束时同时满足两项投递与一项保密条件就能过关。

![第一场晚宴的桌面实机画面](evidence/desktop.png)

## 开席

需要现代浏览器与一个静态 HTTP 服务。项目无打包步骤，也无需联网下载字体、脚本或素材。在本项目目录执行：

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

打开 <http://127.0.0.1:8000/>。在右上方 **Invitation** 选择三个独立关卡；每关初始布局都还需要调整。页面操作为英文。

1. 查看 **Your conditions**。例如第一关，Iris 持有的 Ruby 要在第二拍结束前传给 Alma；Jude 持有的 Pearl 要在第二拍结束前传给 Milo。Cleo 全程不能听见 Ruby。
2. 依次点击两张席卡交换。每人名下从左往右三个符号对应三拍中的动作。› 为沿桌面顺时针转述给邻座，‹ 为逆时针，– 为暂时保留。顶部 Alma 永远静止。
3. 点 **Start whispers**，再逐拍推进。每人在有方向的拍子把所有收到且未转述过的秘密传出；全桌先决定发送，拍末统一收件。已转述过的秘密，即使再次传回也不能再传。Diamond ◆ 和 Circle ○ 区分两条消息。
4. 点数字查看对应拍末，**Whisper trail** 列出发信人、收件人以及重复投递。第三拍报告胜负。点 **Edit seats** 或 **Setup** 回到当前排席重新挑战。**Restore opening seats** 可恢复初始席次。键盘 Tab 选择座位和控件，Enter 或空格操作。

最近一桌和拍次自动存在当前浏览器的此站点。**Replay files → Download replay** 保存 JSON，**Open replay** 重建同一关、席位、拍次及投递结果。更换设备可携带此文件。若要直接体验成功回放，可打开 [第一关胜局样本](evidence/winning-replay.json)。版本 1 复盘依赖随本作发布的固定三关。

## 验算

运行应用无需 Node。引擎检验使用 Node.js 18+，实测 Node.js 24.22.3。下列两条命令分别验证规则边界，并打印每一关全部胜局及最少换座次数。后者包含答案。

```sh
node tests/engine.test.mjs
node tools/audit.mjs
```

|邀请|候选席次|胜局|距初始的最少交换|两信按时却泄密|
|---|---:|---:|---:|---:|
|The First Toast|120|6|3|2|
|After Dusk|120|2|2|2|
|The Last Course|120|2|3|2|

全部结果见 [枚举输出](evidence/v0-enumeration.jsonl)。例如第一关的一种胜局，从固定主持开始顺时针为 Alma、Jude、Milo、Felix、Cleo、Iris。第一拍 Iris 将 Ruby 给 Alma，第二拍 Jude 将 Pearl 给 Milo，第三拍 Milo 又将 Pearl 回给 Jude，Cleo 始终没有听到 Ruby。

浏览器自测使用 Python 3.12、Playwright 1.62、Chromium 156。Python 已安装 Playwright 且 PATH 有 Chromium 时：

```sh
python3 tools/browser_check.py --out /tmp/whisper-table-check
```

无系统 Chromium 时，可安装 Playwright 并运行 `python3 -m playwright install chromium`；脚本会使用 Playwright 的浏览器。亦可用 `CHROMIUM` 指向可执行文件。脚本临时启动回环服务，真实操作点击、键盘、触控、重开与文件导入导出。参考输出：

```text
desktop: rules focus, wrong table, keyboard swaps, win, rewind, reload, export, invalid/valid import passed
mobile: touch swap, step, 320–1280px viewport width passed
page errors: 0
```

[小屏实机](evidence/mobile.png) · [胜局实机](evidence/resolved.png) · [立项、三项参照及四个视觉方向](docs/design.md)

## 版本记录

|阶段|要解决的问题|作品变化与验证|仍待回答|
|---|---|---|---|
|V0|五位可动宾客与三拍是否能形成紧凑而有解的谜题|实现同步传播引擎，确定三组动作谱、持信人、收件与禁闻条件。每关遍历 120 种席次，胜局数、交换距离、泄密反例见上表。|仅靠枚举不能证明玩家容易读懂符号。|
|V1|玩家能否实际换座、验证失败、调整到胜局并转移复盘|完成带独立人物肖像的晚宴桌、条件追踪、逐拍日志、存档与导入。Chromium 桌面和窄屏操作通过，保存并重开实际胜局。异常导入保留原桌。|固定三关；玩家需结合同桌邻座和谱面推断下一拍。尚待独立试玩与视觉审查。|

源码入口为 `index.html`、`app.mjs` 和 `style.css`。计算规则和只读关卡在 `engine.mjs`、`levels.mjs`；肖像和桌面静物在 `drawing.mjs`，均为原创 Canvas 绘图。使用系统 Georgia、Arial 及可用字形回退；没有随包分发的第三方图片、字体或运行库。项目负责人为本批登记的 P09 实作代理。源代码、原创文案及插画使用 [MIT 许可证](LICENSE)。

### V2 · 对照座次核读

三项约束现在排在桌形上方。每个动作标出拍次，选第一张席卡可读到三个方向的全称。回看任一拍时，发信或收信的席位显示 Send / Hear 与秘密形状，右栏继续区分首次和重复收件。按上方 Chromium 命令复核桌面胜局第三拍和 390 px 手机换座；计算引擎沿用 V1。[评审观察](reviews/visual.md)

### V3 · 先押下一拍，再看传播路径

桌下展开 **Trace a secret & predict the next beat**，选择 Ruby 或 Pearl。先指定下一拍收件人，或选 Nobody passes it，再按 Reveal next beat。结果同时显示你的预判和实际收件人。路线从初始持有人排到所选拍，包含暂留与重复投递；点击某行拍号可退回该帧重新推演。改席后旧预测清空，临时预判仅用于本次推演。v1 文件仍可带走席次、拍次并重建两条轨迹。

Chromium 桌面重开第一关胜局，验证正确预测 Iris → Alma、错误预测无人交接、以及最终回传 Jude 的重复收件；390 px 触控完成选话题、预判与揭晓。复跑六项引擎测试，独立逐路径脚本 `node reviews/trace-check.mjs "$PWD"` 对三关分别核对 480 个帧，胜局各 6、2、2。仍仅含固定三关，未进行真人难度测量。[桌面逐拍回放](evidence/route-replay.png) · [手机预测结果](evidence/phone-prediction.png)
