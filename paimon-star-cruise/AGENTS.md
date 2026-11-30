# 千星奇域 Vibe Coding 工作约定（重建版）

进入工程先读 codex_memory.json 和 docs/VALIDATION.md。用户的明确要求优先。Windows 已安装原神及编辑器，云端负责源码、Beyond 离线试玩和真实 GIL 候选。手动发布由用户决定并执行。

- 玩家操控派蒙。七元素按钮、颜色、图标、反应及伤害公式对齐原神，关卡基础数值单独定义。图元重绘形象与官方模型应清楚标注。
- UI 改动采用用户指定的 [juglanshutao-sudo/codex-designer](https://github.com/juglanshutao-sudo/codex-designer)。保留改前截图，以原生关卡控件实现设计，分别验证桌面与触屏。独立评审只看实测截图和玩家目标，把评分和待改项记入开发记录。
- Lua 是本关卡的玩法来源。官方接口优先查官方样本与文档，使用的社区工具记录实际版本、输入、输出和限制。只为验证过的操作写成功。
- 每版分别记录规则测试、模拟器、GIL 读回、官方编辑器、实机试玩及发布后的状态。切勿沿用旧版本的通过项。
- 只读处理用户资源和存档，默认 MILIASTRA_ALLOW_LIVE_WRITE=0。构建只操作本项目的独立副本。
- 用户可以用“选项i”文字回答。预览优先在聊天中展示真实截帧。重大版本保留完整的可带走的源码和工程包。新的 UI 版本先供用户预览，用户明确同意同步后再上传到 juglanshutao-sudo。
- 开发记录维护在 docs/WORKLOG.md、docs/VALIDATION.md 和 codex_memory.json。初始用户附件与转录恢复内容注明来源。
