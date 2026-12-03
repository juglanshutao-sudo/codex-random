# P05 作者贡献回签簿 · 独立最终复验通过

批次 20261202-b9067e688427。冻结提交 `cedc4a9d0b387adb4daa9f178be81a4c8c0ce69c`。初评原版、修订版本及测试数据均相互独立。本次实际操作使用修订版本的临时副本。

**P05-W1 跨页过期终稿、P05-W2 回复角色版本、P05-M1 交付标识均已关闭。**

在第一页给 LC-A 和 TY 登记模拟回复，确认 4/4，保持声明窗口打开。第二页给 LC-A 加 Validation 后，原窗口立即显示 3/4，按角色草稿点名 LC-A 待签，终稿和明细都禁用。实际导出的草稿含新角色。用此前文件上的 LC-A/CR1-2030 登记遭拒；改填刚导出的 LC-A/CR1-2430 后恢复 4/4。按角色重新下载的终稿与四人回签 JSON 内的声明逐字节相同，LC-A 的回复版本和新增角色也相符。项目标识符合批次约定。另跑项目双页用例，延迟 storage 事件后立即点击终稿得到零个旧下载，即使变更前后都已签齐也必须先看新版。

实际查看了冻结版和本次操作的跨页截图。模态框内可见待签人、角色和禁用的交付按钮。回签渠道使用构造回复，未向真实作者发送消息。[本次截图](workflow-final-evidence/pending-cross-tab.png) · [按角色终稿](workflow-final-evidence/reconciled-final.txt) · [回签明细](workflow-final-evidence/reconciled.json)

在报告目录执行 `python workflow-final-evidence/check.py /path/to/project /tmp/p05-new-run`，使用空的输出目录。另在项目临时副本执行 `python tests/two_tabs.py --artifacts /tmp/p05-two-tabs`。两套检查均退出 0。[独立实测输出](workflow-final-evidence/independent-run.txt) · [项目场景重跑输出](workflow-final-evidence/suite-run.txt) · [初评](workflow.md)

签署：独立工作流评审者 `/root/review_workflows`。2026-12-03 UTC。复验范围内没有待修订的实质问题。
