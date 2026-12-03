# P07 投袋赛回合判分簿 · 独立最终复验通过

批次 20261202-b9067e688427。冻结提交 `cedc4a9d0b387adb4daa9f178be81a4c8c0ce69c`。初评原版、修订版本及测试数据均相互独立。本次实际操作使用修订版本的临时副本。

**P07-W1 原始袋位、修订顺序与后续开投变化不可追溯已关闭。**

从 12∶6 的五轮备份开始。第一回合把 A 第 1 袋由洞内改成无分，刷新后接续草稿；预览准确指出改为 9∶6，第 2、3 回合从 A 开投改为 B。再次把同一袋由无分改成板上，总分变成 10∶6。导出、重新导入并刷新，再从改判流水重新下载文字报告。两笔均保留各自前后八袋、两个方向的开投变化及最终比分，原始封存顺序可核对。

另跑完整桌面和手机回归，包括三次连续改判中终局提前、回合暂停与恢复、比赛重新进行、旧版仅有次数时标明历史缺口。查看了手机端恢复终局的凭据和本次独立操作的预览。使用构造比赛，未在真实赛事执裁。[改判前的逐轮预览](workflow-final-evidence/independent-preview.png) · [连续两笔的备份](workflow-final-evidence/twice.json) · [恢复后重新导出的文字判分簿](workflow-final-evidence/restored-report.txt)

在报告目录执行 `python workflow-final-evidence/check.py /path/to/project /tmp/p07-new-run`，使用空的输出目录。另在项目临时副本执行 `python tests/browser.py`。两套检查均退出 0。[独立实测输出](workflow-final-evidence/independent-run.txt) · [项目场景重跑输出](workflow-final-evidence/suite-run.txt) · [初评](workflow.md)

签署：独立工作流评审者 `/root/review_workflows`。2026-12-03 UTC。复验范围内没有待修订的实质问题。
