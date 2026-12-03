# P06 花样保留加减针单 · 独立最终复验通过

批次 20261202-b9067e688427。冻结提交 `cedc4a9d0b387adb4daa9f178be81a4c8c0ce69c`。初评原版、修订版本及测试数据均相互独立。本次实际操作使用修订版本的临时副本。

**P06-W1 旧页覆盖新存档已关闭，命名恢复和冲突副本路径通过。**

分别在两页打开 Waist，在第一页另存 New sleeve，旧页继续勾 Waist。各自刷新，Waist 保有第 1、2 段，New sleeve 仍无勾选。两个视图随后分别在同一 New sleeve 勾第 4、7 段，第二次保存触发冲突。选「保留副本」后原件保有第 4 段，副本保有第 7 段。在 390px 视图通过纸样簿切换回 Waist 和副本，两套数据完整。重新导出 Waist 的 JSON 和纸本，24→21 并针位 4、12、20，PDF 确认两段已织。副本重新导出的 60→69 M1 九处间隙和既有公开算例一致。

另跑项目工作簿用例验证同时写入一个修订只提交一次，配额错误后可导出内存进度，旧版纸样能迁移。查看了同名腰线在冻结版手机截图的 2/12 状态及实际复验的手机页。纸样验证基于浏览器、PDF 和逐针输出，未做实物编织。[腰线 PDF](workflow-final-evidence/recovered-waist.pdf) · [原件映射](workflow-final-evidence/recovered-waist.json) · [冲突副本映射](workflow-final-evidence/recovered-sleeve-copy.json)

在报告目录执行 `python workflow-final-evidence/check.py /path/to/project /tmp/p06-new-run`，使用空的输出目录。另在项目临时副本执行 `python tests/workbook.py --output /tmp/p06-workbook`。两套检查均退出 0。[独立实测输出](workflow-final-evidence/independent-run.txt) · [项目场景重跑输出](workflow-final-evidence/suite-run.txt) · [初评](workflow.md)

签署：独立工作流评审者 `/root/review_workflows`。2026-12-03 UTC。复验范围内没有待修订的实质问题。
