# 派蒙的星海巡航 · 七元素重建版

## 本次保存的版本

[下载 Windows 可编辑工程 ZIP](https://github.com/juglanshutao-sudo/codex-random/raw/refs/heads/main/paimon-star-cruise/downloads/paimon-star-cruise.zip) · [ZIP 校验值](https://github.com/juglanshutao-sudo/codex-random/raw/refs/heads/main/paimon-star-cruise/downloads/paimon-star-cruise.zip.sha256) · [直接下载 GIL 候选](https://github.com/juglanshutao-sudo/codex-random/raw/refs/heads/main/paimon-star-cruise/exports/candidate/5ebcf70f3b9210ce/element-flight.gil)

21 项规则测试与 25 项模拟器检查通过。Windows 官方编辑器加载与实机试玩待验。[验收记录](docs/VALIDATION.md) · [Windows 交接步骤](docs/WINDOWS.md) · [找回的历史版本](https://github.com/juglanshutao-sudo/codex-random/tree/main/paimon-star-cruise/archive)

![派蒙触发超载时的桌面模拟器实测画面](https://github.com/juglanshutao-sudo/codex-random/raw/refs/heads/main/paimon-star-cruise/evidence/simulator-overload.png)

操控由 UI 图元绘制的派蒙，在三条航路间拦截 12 个敌人。先以水弹或草弹给敌人附着元素，再用另一种元素命中，战场上会出现草原核。用雷弹击中草原核可触发超绽放追踪。七个图标可以直接选元素，普通攻击键射击，WASD 移动。奇匠键 1 开始或轮换元素、2 暂停、3 重开。

本项目根据 11 月 14 日对话中保留的关卡规格、命令输出和截图重新制作。docs/recovery 保存能从记录抄回的部分。当前版独立验收结果见 docs/VALIDATION.md，Windows 官方编辑器与试玩步骤见 docs/WINDOWS.md。

## 获取关卡与继续编辑

- 完整关卡的二进制文件由 exports/candidate-build.json 中的 file 指向。请在 Windows 中用一份独立副本进行首次官方加载。
- assets/project.save.json 是可打开的 Beyond Simulator 工程，附带 UI 与 Lua；exports 中的 GIA 是组件包。
- src 中保留 Lua 玩法和界面源码，scripts/build-game.py 生成工程。图元和控件布局见 scripts/paimon_art.py 和界面构建脚本。
- 使用 scripts/package_handoff.py 生成带校验的源码、证据和关卡备份。work、node_modules 与凭据排除在交接包外。

## 从源码构建

使用 Node.js 22.12 或更高版本、Python 3.10 或更高版本、npm 和 Git。在项目根目录执行：

```sh
npm ci
python scripts/build-candidate-setup.py
python scripts/verify.py
python scripts/package_handoff.py
```

构建工具将上游依赖装在本项目 work/deps/real-mcp 中，真实模拟器和 GIL 构建器都通过本地 stdio 运行。首次下载工具和图标需要网络。默认基底是上游脱敏测试存档，原始文件只读。若已有本机编辑器创建的空白关卡副本，可运行 python scripts/verify.py --base PATH。每次重建重新计算候选哈希。

## 输入新需求和素材

```sh
python scripts/intake.py --brief-file spec/BRIEF.md --assets my-assets.zip
```

脚本读取需求文本和素材名称、字节数、SHA-256，输出 JSON；无素材时可省略 --assets。由开发 Agent 据此更新规格、源码、控件与验证用例。素材的千星兼容性在编辑器里核验。

## 开发依赖

[Beyond Simulator](https://github.com/1475505/miliastra-beyond-simulator) 0.6.1 用于自动输入、截帧、GIA 导出。[8itlab 的千星 MCP](https://github.com/8itlab/genshin-miliastra-mcp/tree/bcc75795ebf17271612332fc81645336686bd94c) 固定到 bcc75795，负责二进制导入、节点编译和读回。公式参考和机制简化范围见 spec/BRIEF.md 与 docs/recovery/REACTIONS-2026-11-14.md。
